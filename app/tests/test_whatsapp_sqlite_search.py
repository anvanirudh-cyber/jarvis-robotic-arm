from datetime import datetime, timezone
from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest

from src.integrations.whatsapp_sqlite_search import (
    MAX_MESSAGE_LENGTH,
    MAX_RESULTS,
    MAX_SCAN_ROWS,
    WhatsAppDatabaseSearchError,
    WhatsAppSQLiteSearch,
)
from src.tools.whatsapp_database_search_tool import WhatsAppDatabaseSearchTool


APPLE_EPOCH = datetime(2001, 1, 1, tzinfo=timezone.utc)


def timestamp(year, month, day):
    value = datetime(year, month, day, tzinfo=timezone.utc)
    return (value - APPLE_EPOCH).total_seconds()


class WhatsAppSQLiteSearchTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "ChatStorage.sqlite"
        with closing(sqlite3.connect(self.database_path)) as connection:
            connection.executescript(
                """
                CREATE TABLE ZWACHATSESSION (
                    Z_PK INTEGER PRIMARY KEY,
                    ZCONTACTJID TEXT,
                    ZCONTACTIDENTIFIER TEXT,
                    ZPARTNERNAME TEXT
                );
                CREATE TABLE ZWAMESSAGE (
                    Z_PK INTEGER PRIMARY KEY,
                    ZCHATSESSION INTEGER,
                    ZMESSAGEDATE TIMESTAMP,
                    ZFROMJID TEXT,
                    ZTEXT TEXT,
                    ZISFROMME INTEGER
                );
                CREATE INDEX Z_WAMessage_chat_date
                    ON ZWAMESSAGE(ZCHATSESSION, ZMESSAGEDATE);
                INSERT INTO ZWACHATSESSION VALUES
                    (1, '15550000001@s.whatsapp.net', '15550000001@s.whatsapp.net', 'Alex');
                INSERT INTO ZWACHATSESSION VALUES
                    (2, '15550000002@s.whatsapp.net', '15550000002@s.whatsapp.net', 'Riley');
                INSERT INTO ZWAMESSAGE VALUES
                    (1, 1, 788918400, '15550000001@s.whatsapp.net', 'Project plan ready', 0);
                INSERT INTO ZWAMESSAGE VALUES
                    (2, 1, 789004800, '15550000001@s.whatsapp.net', 'Lunch tomorrow?', 0);
                INSERT INTO ZWAMESSAGE VALUES
                    (3, 2, 789004800, '15550000002@s.whatsapp.net', 'Project review', 1);
                """
            )
            connection.commit()
        self.searcher = WhatsAppSQLiteSearch(self.database_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_contact_keyword_and_inclusive_date_filters(self):
        found = self.searcher.search(
            contact="alex",
            query="PROJECT",
            start_date="2026-01-01",
            end_date="2026-01-01",
        )

        self.assertEqual(len(found["messages"]), 1)
        self.assertEqual(found["messages"][0]["chat"], "Alex")
        self.assertEqual(found["messages"][0]["text"], "Project plan ready")

    def test_contact_only_search_returns_recent_messages(self):
        found = self.searcher.search(contact="Riley")

        self.assertEqual([item["text"] for item in found["messages"]], ["Project review"])
        self.assertEqual(found["messages"][0]["sender"], "me")

    def test_search_is_read_only(self):
        original_size = self.database_path.stat().st_size
        self.searcher.search(query="project")
        self.assertEqual(self.database_path.stat().st_size, original_size)
        connection = sqlite3.connect(self.database_path.as_uri() + "?mode=ro", uri=True)
        try:
            with self.assertRaises(sqlite3.OperationalError):
                connection.execute("INSERT INTO ZWAMESSAGE VALUES (4, 1, 0, '', 'x', 0)")
        finally:
            connection.close()

    def test_search_requires_at_least_one_filter(self):
        with self.assertRaisesRegex(ValueError, "Provide a contact"):
            self.searcher.search()

    def test_date_range_must_be_ordered_and_iso_date_only(self):
        with self.assertRaisesRegex(ValueError, "on or before"):
            self.searcher.search(start_date="2025-02-01", end_date="2025-01-01")
        with self.assertRaisesRegex(ValueError, "YYYY-MM-DD"):
            self.searcher.search(query="a", start_date="not-a-date")

    def test_results_and_message_text_are_bounded(self):
        with closing(sqlite3.connect(self.database_path)) as connection:
            connection.execute(
                "INSERT INTO ZWAMESSAGE VALUES (?, ?, ?, ?, ?, ?)",
                (4, 1, timestamp(2025, 1, 1), "sender", "x" * (MAX_MESSAGE_LENGTH + 50), 0),
            )
            for message_id in range(5, 5 + MAX_RESULTS + 3):
                connection.execute(
                    "INSERT INTO ZWAMESSAGE VALUES (?, ?, ?, ?, ?, ?)",
                    (message_id, 1, timestamp(2025, 1, 1), "sender", "same", 0),
                )
            connection.commit()
        found = self.searcher.search(query="same", limit=MAX_RESULTS + 100)
        self.assertEqual(len(found["messages"]), MAX_RESULTS)
        long_result = self.searcher.search(query="x" * 20)
        self.assertEqual(len(long_result["messages"][0]["text"]), MAX_MESSAGE_LENGTH)

    def test_candidate_scan_is_capped_and_reported(self):
        with closing(sqlite3.connect(self.database_path)) as connection:
            connection.executemany(
                "INSERT INTO ZWAMESSAGE VALUES (?, ?, ?, ?, ?, ?)",
                (
                    (message_id, 1, timestamp(2025, 1, 1), "sender", "unmatched", 0)
                    for message_id in range(4, 4 + MAX_SCAN_ROWS + 10)
                ),
            )
            connection.commit()
        found = self.searcher.search(query="missing")
        self.assertEqual(found["scanned"], MAX_SCAN_ROWS)
        self.assertTrue(found["scan_limit_reached"])
        self.assertEqual(found["messages"], [])

    def test_unsupported_schema_returns_safe_error(self):
        other = Path(self.temp_dir.name) / "unsupported.sqlite"
        with closing(sqlite3.connect(other)) as connection:
            connection.execute("CREATE TABLE unrelated (id INTEGER)")
            connection.commit()
        with self.assertRaises(WhatsAppDatabaseSearchError):
            WhatsAppSQLiteSearch(other).search(query="hello")


class WhatsAppDatabaseSearchToolTests(unittest.TestCase):
    def test_maps_filters_and_returns_scan_notice(self):
        class Searcher:
            def search(self, **kwargs):
                self.kwargs = kwargs
                return {"messages": [], "scanned": MAX_SCAN_ROWS, "scan_limit_reached": True}

        searcher = Searcher()
        tool = WhatsAppDatabaseSearchTool(searcher)
        result = tool.execute({"contact": "Alex", "keyword": "plan", "start_date": "2025-01-01"})

        self.assertEqual(searcher.kwargs["contact"], "Alex")
        self.assertEqual(searcher.kwargs["query"], "plan")
        self.assertEqual(searcher.kwargs["start_date"], "2025-01-01")
        self.assertTrue(result["scan_limit_reached"])
        self.assertIn("narrow", result["notice"])

    def test_validation_error_is_returned(self):
        tool = WhatsAppDatabaseSearchTool(WhatsAppSQLiteSearch("/missing/ChatStorage.sqlite"))
        result = tool.execute({})
        self.assertIn("Provide a contact", result["error"])


if __name__ == "__main__":
    unittest.main()
