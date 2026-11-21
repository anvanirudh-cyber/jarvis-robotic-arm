import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from src.memory.memory_store import MemoryStore


class TestMemoryStore(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.file_path = (
            Path(self.temp_dir.name)
            / "memories.json"
        )
        self.store = MemoryStore(
            self.file_path
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_store_starts_empty(self):
        self.assertEqual(
            self.store.all(),
            [],
        )

    def test_add_memory(self):
        memory = self.store.add(
            "I prefer scenic routes when traveling."
        )

        self.assertIn(
            "id",
            memory,
        )
        self.assertEqual(
            memory["text"],
            "I prefer scenic routes when traveling.",
        )
        self.assertIn(
            "created_at",
            memory,
        )

        memories = self.store.all()

        self.assertEqual(
            len(memories),
            1,
        )

    def test_memory_persists(self):
        self.store.add(
            "I prefer Indian restaurants."
        )

        new_store = MemoryStore(
            self.file_path
        )

        memories = new_store.all()

        self.assertEqual(
            len(memories),
            1,
        )
        self.assertEqual(
            memories[0]["text"],
            "I prefer Indian restaurants.",
        )

    def test_search(self):
        self.store.add(
            "I prefer Indian restaurants."
        )
        self.store.add(
            "I like scenic routes."
        )

        results = self.store.search(
            "Indian"
        )

        self.assertEqual(
            len(results),
            1,
        )
        self.assertEqual(
            results[0]["text"],
            "I prefer Indian restaurants.",
        )

    def test_delete(self):
        memory = self.store.add(
            "I like badminton."
        )

        deleted = self.store.delete(
            memory["id"]
        )

        self.assertTrue(deleted)
        self.assertEqual(
            self.store.all(),
            [],
        )

    def test_delete_unknown_memory(self):
        deleted = self.store.delete(
            "mem_does_not_exist"
        )

        self.assertFalse(deleted)

    def test_clear(self):
        self.store.add(
            "Memory one"
        )
        self.store.add(
            "Memory two"
        )

        self.store.clear()

        self.assertEqual(
            self.store.all(),
            [],
        )

    def test_add_memory_defaults_to_permanent(self):
        memory = self.store.add(
            "I prefer scenic routes when traveling."
        )

        self.assertEqual(
            memory["memory_type"],
            "permanent",
        )
        self.assertIsNone(
            memory["expires_at"],
        )
        self.assertIn(
            "updated_at",
            memory,
        )

    def test_add_conversation_defaults_to_seven_days(self):
        before = datetime.now(timezone.utc)

        memory = self.store.add_conversation(
            "We discussed improving JARVIS memory."
        )

        after = datetime.now(timezone.utc)

        self.assertEqual(
            memory["memory_type"],
            "conversation",
        )

        expires_at = datetime.fromisoformat(
            memory["expires_at"]
        )

        expected_min = before + timedelta(days=7)
        expected_max = after + timedelta(days=7)

        self.assertGreaterEqual(
            expires_at,
            expected_min,
        )
        self.assertLessEqual(
            expires_at,
            expected_max,
        )

    def test_add_temporary_memory(self):
        expires_at = (
            datetime.now(timezone.utc)
            + timedelta(days=3)
        ).isoformat()

        memory = self.store.add_temporary(
            "I am working on a temporary project.",
            expires_at,
        )

        self.assertEqual(
            memory["memory_type"],
            "temporary",
        )
        self.assertEqual(
            memory["expires_at"],
            expires_at,
        )

    def test_expired_memory_is_removed_from_active(self):
        expires_at = (
            datetime.now(timezone.utc)
            - timedelta(minutes=1)
        ).isoformat()

        self.store.add_temporary(
            "This memory should expire.",
            expires_at,
        )

        active = self.store.active()

        self.assertEqual(
            active,
            [],
        )

        self.assertEqual(
            self.store.all(),
            [],
        )

    def test_active_keeps_unexpired_memory(self):
        expires_at = (
            datetime.now(timezone.utc)
            + timedelta(days=1)
        ).isoformat()

        memory = self.store.add_temporary(
            "This memory should remain active.",
            expires_at,
        )

        active = self.store.active()

        self.assertEqual(
            len(active),
            1,
        )
        self.assertEqual(
            active[0]["id"],
            memory["id"],
        )

    def test_permanent_memory_does_not_expire(self):
        memory = self.store.add(
            "This should always remain.",
        )

        active = self.store.active()

        self.assertEqual(
            len(active),
            1,
        )
        self.assertEqual(
            active[0]["id"],
            memory["id"],
        )

    def test_expired_memory_is_not_returned_by_search(self):
        expires_at = (
            datetime.now(timezone.utc)
            - timedelta(minutes=1)
        ).isoformat()

        self.store.add_temporary(
            "This expired memory should not be searchable.",
            expires_at,
        )

        results = self.store.search(
            "expired"
        )

        self.assertEqual(
            results,
            [],
        )

    def test_invalid_memory_type_is_rejected(self):
        with self.assertRaises(ValueError):
            self.store.add(
                "Invalid memory type.",
                memory_type="invalid",
            )

    def test_temporary_memory_requires_expiration(self):
        with self.assertRaises(ValueError):
            self.store.add_temporary(
                "Temporary memory without expiration.",
                None,
            )

    def test_expired_memory_cleanup_returns_count(self):
        expired_at = (
            datetime.now(timezone.utc)
            - timedelta(minutes=1)
        ).isoformat()

        self.store.add_temporary(
            "Expired memory one.",
            expired_at,
        )
        self.store.add_temporary(
            "Expired memory two.",
            expired_at,
        )

        removed = self.store.cleanup_expired()

        self.assertEqual(
            removed,
            2,
        )


if __name__ == "__main__":
    unittest.main()