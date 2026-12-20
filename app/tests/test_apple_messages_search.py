import sqlite3
import tempfile
import unittest
from pathlib import Path

from src.integrations.apple_messages_search import AppleMessagesSearch, AppleMessagesSearchError


def fixture(path, variant="modern"):
    db = sqlite3.connect(path)
    db.executescript("""
        CREATE TABLE message (ROWID INTEGER PRIMARY KEY, text TEXT, date INTEGER, handle_id INTEGER);
        CREATE TABLE handle (ROWID INTEGER PRIMARY KEY, id TEXT, person_centric_id TEXT);
        CREATE TABLE chat_message_join (chat_id INTEGER, message_id INTEGER);
        CREATE TABLE chat_handle_join (chat_id INTEGER, handle_id INTEGER);
        CREATE TABLE chat (ROWID INTEGER PRIMARY KEY, display_name TEXT);
    """)
    if variant == "legacy":
        # Older schemas omit person_centric_id; the search only requires handle.id.
        pass
    db.execute("INSERT INTO handle VALUES (1, '+15551234567', 'p1')")
    db.execute("INSERT INTO chat VALUES (10, ?)", ("Alice Example" if variant == "named" else None,))
    db.execute("INSERT INTO chat_handle_join VALUES (10, 1)")
    epoch = 978307200
    db.executemany("INSERT INTO message VALUES (?, ?, ?, 1)", [
        (1, "Project launch moved", 86400 * 1_000_000_000),
        (2, "Lunch plans", 3 * 86400 * 1_000_000_000),
    ])
    db.executemany("INSERT INTO chat_message_join VALUES (10, ?)", [(1,), (2,)])
    db.commit(); db.close()


class AppleMessagesSearchTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "chat.db"
        fixture(self.path)
        self.search = AppleMessagesSearch(self.path)

    def tearDown(self): self.temp.cleanup()

    def test_contact_filter(self):
        result = self.search.search(contact="1555123")
        self.assertEqual(len(result["messages"]), 2)
        self.assertEqual(result["messages"][0]["contact"], "+15551234567")

    def test_named_contact_uses_chat_display_name(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "named.db"; fixture(path, "named")
            result = AppleMessagesSearch(path).search(contact="Alice")
            self.assertEqual(result["messages"][0]["contact"], "Alice Example")

    def test_unnamed_contact_falls_back_to_handle(self):
        self.assertEqual(self.search.search(contact="1555")["messages"][0]["contact"], "+15551234567")

    def test_keyword_filter(self):
        result = self.search.search(query="PROJECT")
        self.assertEqual([m["text"] for m in result["messages"]], ["Project launch moved"])

    def test_inclusive_date_filters(self):
        result = self.search.search(start_date="2001-01-02", end_date="2001-01-02")
        self.assertEqual([m["text"] for m in result["messages"]], ["Project launch moved"])

    def test_schema_variant_and_unsupported_schema(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "legacy.db"; fixture(path, "legacy")
            self.assertEqual(len(AppleMessagesSearch(path).search(contact="1555")["messages"]), 2)
            bad = Path(folder) / "bad.db"; sqlite3.connect(bad).close()
            with self.assertRaises(AppleMessagesSearchError): AppleMessagesSearch(bad).search(contact="1555")


if __name__ == "__main__": unittest.main()
