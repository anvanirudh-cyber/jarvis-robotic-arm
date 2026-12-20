"""Bounded, read-only search of the local WhatsApp Desktop SQLite cache."""

from contextlib import closing
from datetime import date, datetime, time as day_time, timedelta, timezone
from pathlib import Path
import re
import sqlite3
import time as time_module


DEFAULT_CHAT_DB = (
    Path.home()
    / "Library/Group Containers/group.net.whatsapp.WhatsApp.shared/ChatStorage.sqlite"
)
MAX_SCAN_ROWS = 2000
MAX_RESULTS = 10
MAX_FILTER_LENGTH = 160
MAX_MESSAGE_LENGTH = 1200
QUERY_TIMEOUT_SECONDS = 1.0
APPLE_EPOCH = datetime(2001, 1, 1, tzinfo=timezone.utc)


class WhatsAppDatabaseSearchError(RuntimeError):
    pass


def _parse_date(value, field_name):
    if value in (None, ""):
        return None
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise ValueError(f"{field_name} must use YYYY-MM-DD format.")
    try:
        parsed = date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"{field_name} must use YYYY-MM-DD format.") from exc
    return datetime.combine(parsed, day_time.min, tzinfo=timezone.utc)


def _apple_epoch_seconds(value):
    return (value - APPLE_EPOCH).total_seconds()


def _timestamp_expression(column):
    """Normalize common WhatsApp/Core Data timestamp units to Apple-epoch seconds."""
    return (
        f"CASE WHEN ABS({column}) > 1000000000000000 THEN {column} / 1000000000.0 "
        f"WHEN ABS({column}) > 1000000000000 THEN {column} / 1000000.0 "
        f"ELSE CAST({column} AS REAL) END"
    )


class WhatsAppSQLiteSearch:
    def __init__(self, database_path=None):
        self.database_path = Path(database_path).expanduser() if database_path else DEFAULT_CHAT_DB

    def search(
        self,
        *,
        contact=None,
        query=None,
        start_date=None,
        end_date=None,
        limit=5,
    ):
        contact = self._filter_text(contact, "contact")
        query = self._filter_text(query, "query")
        start = _parse_date(start_date, "start_date")
        end = _parse_date(end_date, "end_date")
        if not any((contact, query, start, end)):
            raise ValueError("Provide a contact, keyword, or date filter.")
        if start and end and start > end:
            raise ValueError("start_date must be on or before end_date.")
        result_limit = self._result_limit(limit)

        if not self.database_path.is_file():
            raise WhatsAppDatabaseSearchError("WhatsApp chat database is unavailable.")

        uri = self.database_path.as_uri() + "?mode=ro"
        try:
            with closing(sqlite3.connect(uri, uri=True, timeout=0.25)) as connection:
                connection.row_factory = sqlite3.Row
                deadline = time_module.monotonic() + QUERY_TIMEOUT_SECONDS
                connection.set_progress_handler(
                    lambda: int(time_module.monotonic() >= deadline), 1000
                )
                self._validate_schema(connection)
                rows, truncated = self._read_candidates(
                    connection, contact, start, end
                )
        except sqlite3.OperationalError as exc:
            if "interrupted" in str(exc).casefold():
                raise WhatsAppDatabaseSearchError(
                    "WhatsApp search timed out. Add a narrower filter and retry."
                ) from exc
            raise WhatsAppDatabaseSearchError(
                "Could not read the local WhatsApp database. Check macOS file access."
            ) from exc
        except sqlite3.DatabaseError as exc:
            raise WhatsAppDatabaseSearchError(
                "Could not read the local WhatsApp database."
            ) from exc

        matches = []
        needle = query.casefold() if query else None
        for row in rows:
            text = str(row["text"] or "")
            if needle and needle not in text.casefold():
                continue
            matches.append(
                {
                    "chat": row["chat_name"] or row["chat_jid"] or "Unknown chat",
                    "date": self._format_timestamp(row["message_date"]),
                    "sender": "me" if row["is_from_me"] else (row["sender_jid"] or "Unknown sender"),
                    "text": text[:MAX_MESSAGE_LENGTH],
                }
            )
            if len(matches) >= result_limit:
                break
        return {"messages": matches, "scanned": len(rows), "scan_limit_reached": truncated}

    @staticmethod
    def _filter_text(value, field_name):
        if value is None:
            return None
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field_name} must be non-empty text.")
        value = value.strip()
        if len(value) > MAX_FILTER_LENGTH:
            raise ValueError(f"{field_name} must be {MAX_FILTER_LENGTH} characters or fewer.")
        return value

    @staticmethod
    def _result_limit(value):
        if isinstance(value, bool) or not isinstance(value, int):
            return 5
        return max(1, min(MAX_RESULTS, value))

    @staticmethod
    def _validate_schema(connection):
        required = {
            "ZWAMESSAGE": {"Z_PK", "ZCHATSESSION", "ZMESSAGEDATE", "ZFROMJID", "ZTEXT", "ZISFROMME"},
            "ZWACHATSESSION": {"Z_PK", "ZCONTACTJID", "ZCONTACTIDENTIFIER", "ZPARTNERNAME"},
        }
        for table, required_columns in required.items():
            exists = connection.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name=? LIMIT 1", (table,)
            ).fetchone()
            if not exists:
                raise WhatsAppDatabaseSearchError("WhatsApp database schema is not supported.")
            columns = {
                row[1] for row in connection.execute(f'PRAGMA table_info("{table}")')
            }
            if not required_columns <= columns:
                raise WhatsAppDatabaseSearchError("WhatsApp database schema is not supported.")

    @staticmethod
    def _read_candidates(connection, contact, start, end):
        conditions = ["m.ZCHATSESSION = c.Z_PK"]
        params = []
        if contact:
            escaped_contact = contact.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            pattern = f"%{escaped_contact}%"
            conditions.append(
                "(c.ZPARTNERNAME LIKE ? ESCAPE '\\' COLLATE NOCASE "
                "OR c.ZCONTACTJID LIKE ? ESCAPE '\\' COLLATE NOCASE "
                "OR c.ZCONTACTIDENTIFIER LIKE ? ESCAPE '\\' COLLATE NOCASE)"
            )
            params.extend([pattern] * 3)

        timestamp = _timestamp_expression("m.ZMESSAGEDATE")
        if start:
            conditions.append(f"{timestamp} >= ?")
            params.append(_apple_epoch_seconds(start))
        if end:
            conditions.append(f"{timestamp} < ?")
            params.append(_apple_epoch_seconds(end + timedelta(days=1)))

        sql = f"""
            SELECT m.Z_PK AS message_id, m.ZTEXT AS text,
                   m.ZMESSAGEDATE AS message_date, m.ZFROMJID AS sender_jid,
                   m.ZISFROMME AS is_from_me, c.ZPARTNERNAME AS chat_name,
                   c.ZCONTACTJID AS chat_jid
            FROM ZWAMESSAGE m
            JOIN ZWACHATSESSION c ON c.Z_PK = m.ZCHATSESSION
            WHERE {' AND '.join(conditions)}
            ORDER BY m.ZMESSAGEDATE DESC, m.Z_PK DESC
            LIMIT ?
        """
        rows = connection.execute(sql, [*params, MAX_SCAN_ROWS + 1]).fetchall()
        truncated = len(rows) > MAX_SCAN_ROWS
        return rows[:MAX_SCAN_ROWS], truncated

    @staticmethod
    def _format_timestamp(value):
        if value in (None, "", 0, "0"):
            return None
        raw = float(value)
        magnitude = abs(raw)
        if magnitude > 10**15:
            raw /= 10**9
        elif magnitude > 10**12:
            raw /= 10**6
        return (APPLE_EPOCH + timedelta(seconds=raw)).isoformat()
