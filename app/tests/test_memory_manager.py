import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from src.memory.memory_manager import MemoryManager


class TestMemoryManager(unittest.TestCase):

    def setUp(self):
        self.store = Mock()

        self.store.add.return_value = {
            "id": "mem_1234",
            "text": "I prefer scenic routes.",
            "created_at": "2026-08-22T00:00:00+00:00",
        }

        self.store.all.return_value = []

        self.manager = MemoryManager(
            self.store
        )

    def test_detect_explicit_memory_request(self):
        candidate = self.manager.detect_candidate(
            "remember that I prefer scenic routes"
        )

        self.assertEqual(
            candidate,
            "I prefer scenic routes",
        )

    def test_detect_preference(self):
        candidate = self.manager.detect_candidate(
            "I prefer Indian restaurants when traveling."
        )

        self.assertEqual(
            candidate,
            "I prefer Indian restaurants when traveling.",
        )

    def test_detect_favorite(self):
        candidate = self.manager.detect_candidate(
            "My favorite sport is badminton."
        )

        self.assertEqual(
            candidate,
            "My favorite sport is badminton.",
        )

    def test_normal_statement_is_not_memory(self):
        candidate = self.manager.detect_candidate(
            "The weather is nice today."
        )

        self.assertIsNone(candidate)

    def test_confirmation(self):
        response = self.manager.request_confirmation(
            "I prefer scenic routes."
        )

        self.assertIn(
            "would you like me to remember",
            response.lower(),
        )

        self.assertTrue(
            self.manager.has_pending()
        )

    def test_confirm_saves_memory(self):
        self.manager.request_confirmation(
            "I prefer scenic routes."
        )

        memory = self.manager.confirm()

        self.store.add.assert_called_once_with(
            "I prefer scenic routes."
        )

        self.assertEqual(
            memory["id"],
            "mem_1234",
        )

        self.assertFalse(
            self.manager.has_pending()
        )

    def test_reject_discards_memory(self):
        self.manager.request_confirmation(
            "I prefer scenic routes."
        )

        result = self.manager.reject()

        self.assertTrue(result)

        self.store.add.assert_not_called()

        self.assertFalse(
            self.manager.has_pending()
        )

    def test_format_empty_memories(self):
        self.store.all.return_value = []

        result = self.manager.format_memories()

        self.assertEqual(
            result,
            "I don't have any saved memories, Sir.",
        )

    def test_format_memories(self):
        self.store.all.return_value = [
            {
                "id": "mem_1",
                "text": "I prefer Indian food.",
            },
            {
                "id": "mem_2",
                "text": "I like scenic routes.",
            },
        ]

        result = self.manager.format_memories()

        self.assertIn(
            "1. I prefer Indian food.",
            result,
        )

        self.assertIn(
            "2. I like scenic routes.",
            result,
        )

    def test_forget_existing_memory(self):
        self.store.all.return_value = [
            {
                "id": "mem_1",
                "text": "I prefer Indian food.",
            }
        ]

        self.store.delete.return_value = True

        result = self.manager.forget(
            "I prefer Indian food."
        )

        self.assertTrue(result)

        self.store.delete.assert_called_once_with(
            "mem_1"
        )

    def test_forget_unknown_memory(self):
        self.store.all.return_value = [
            {
                "id": "mem_1",
                "text": "I prefer Indian food.",
            }
        ]

        result = self.manager.forget(
            "I like pizza."
        )

        self.assertFalse(result)

        self.store.delete.assert_not_called()

    def test_forget_is_case_insensitive(self):
        self.store.all.return_value = [
            {
                "id": "mem_1",
                "text": "I Prefer Indian Food.",
            }
        ]

        self.store.delete.return_value = True

        result = self.manager.forget(
            "i prefer indian food."
        )

        self.assertTrue(result)

        self.store.delete.assert_called_once_with(
            "mem_1"
        )

    def test_forget_all(self):
        self.manager.forget_all()

        self.store.clear.assert_called_once()


if __name__ == "__main__":
    unittest.main()