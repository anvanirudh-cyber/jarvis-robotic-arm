"""Bounded, read-only search of the local Apple Messages database."""
from contextlib import closing
from datetime import date, datetime, time, timedelta
from pathlib import Path
import re
import sqlite3

DEFAULT_DATABASE = Path.home() / "Library/Messages/chat.db"
MAX_SCAN_ROWS = 2000

class AppleMessagesSearchError(RuntimeError):
    pass

def _date(value, field):
    if value in (None, ""):
        return None
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise ValueError(f"{field} must use YYYY-MM-DD format.")
    try: return date.fromisoformat(value)
    except ValueError as exc: raise ValueError(f"{field} must use YYYY-MM-DD format.") from exc

class AppleMessagesSearch:
    def __init__(self, database_path=None):
        self.database_path = Path(database_path).expanduser() if database_path else DEFAULT_DATABASE

    def search(self, *, contact=None, query=None, start_date=None, end_date=None, limit=5):
        for value, name in ((contact, "contact"), (query, "keyword")):
            if value is not None and (not isinstance(value, str) or not value.strip() or len(value.strip()) > 160):
                raise ValueError(f"{name} must be non-empty text of at most 160 characters.")
        contact = contact.strip() if contact else None
        query = query.strip() if query else None
        start, end = _date(start_date, "start_date"), _date(end_date, "end_date")
        if not any((contact, query, start, end)): raise ValueError("Provide a contact, keyword, or date filter.")
        if start and end and start > end: raise ValueError("start_date must be on or before end_date.")
        limit = max(1, min(10, limit)) if isinstance(limit, int) and not isinstance(limit, bool) else 5
        if not self.database_path.is_file(): raise AppleMessagesSearchError("Apple Messages database is unavailable.")
        try:
            with closing(sqlite3.connect(self.database_path.as_uri()+"?mode=ro", uri=True, timeout=.25)) as db:
                db.row_factory = sqlite3.Row
                self._schema(db)
                clauses, args = [], []
                if contact:
                    clauses.append("(h.id LIKE ? ESCAPE '\\' COLLATE NOCASE OR ch.display_name LIKE ? ESCAPE '\\' COLLATE NOCASE)")
                    pat="%"+contact.replace("\\","\\\\").replace("%","\\%").replace("_","\\_")+"%"; args += [pat,pat]
                if query: clauses.append("m.text LIKE ? ESCAPE '\\' COLLATE NOCASE"); args.append("%"+query.replace("\\","\\\\").replace("%","\\%").replace("_","\\_")+"%")
                ts="CASE WHEN m.date > 100000000000 THEN m.date / 1000000000.0 ELSE m.date END"
                epoch=datetime(2001,1,1)
                if start: clauses.append(ts+">=?"); args.append((datetime.combine(start,time.min)-epoch).total_seconds())
                if end: clauses.append(ts+"<?"); args.append((datetime.combine(end+timedelta(days=1),time.min)-epoch).total_seconds())
                rows=db.execute("SELECT m.text, m.date, h.id contact, ch.display_name FROM message m LEFT JOIN chat_message_join j ON j.message_id=m.ROWID LEFT JOIN chat ch ON ch.ROWID=j.chat_id LEFT JOIN handle h ON h.ROWID=m.handle_id WHERE "+" AND ".join(clauses)+" ORDER BY m.date DESC, m.ROWID DESC LIMIT ?", [*args,MAX_SCAN_ROWS]).fetchall()
        except sqlite3.DatabaseError as exc: raise AppleMessagesSearchError("Could not read the local Apple Messages database or its schema is unsupported.") from exc
        return {"messages":[{"contact":r["display_name"] or r["contact"] or "Unknown contact", "date":datetime(2001,1,1)+timedelta(seconds=(r["date"] or 0)/ (1e9 if abs(r["date"] or 0)>100000000000 else 1)), "text":(r["text"] or "")[:1200]} for r in rows[:limit]],"scanned":len(rows),"scan_limit_reached":len(rows)==MAX_SCAN_ROWS}

    @staticmethod
    def _schema(db):
        for table, cols in {"message":{"ROWID","text","date","handle_id"},"handle":{"ROWID","id"},"chat_message_join":{"chat_id","message_id"},"chat_handle_join":{"chat_id","handle_id"}}.items():
            found={r[1] for r in db.execute(f'PRAGMA table_info("{table}")')}
            if not cols <= found: raise AppleMessagesSearchError("Apple Messages database schema is unsupported.")
