import tempfile
import unittest
from pathlib import Path

from src.memory.memory_lifecycle import (
    MemoryLifecycleManager,
)
from src.memory.memory_store import (
    MEMORY_TYPE_PERMANENT,
    MEMORY_TYPE_TEMPORARY,
    MemoryStore,
)


class TestMemoryLifecycleManager(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()

        self.file_path = (
            Path(self.temp_dir.name)
            / "memories.json"
        )

        self.store = MemoryStore(
            self.file_path
        )

        self.lifecycle = MemoryLifecycleManager(
            self.store
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_request_does_not_save_memory(self):
        self.lifecycle.request_approval(
            "I prefer window seats.",
            recommendation={
                "worth_remembering": True,
                "suggested_type": "temporary",
                "suggested_retention_days": 30,
            },
        )

        self.assertEqual(
            self.store.all(),
            [],
        )

        self.assertTrue(
            self.lifecycle.has_pending_memory()
        )

    def test_yes_saves_permanently(self):
        self.lifecycle.request_approval(
            "I prefer window seats.",
            recommendation={
                "worth_remembering": True,
                "suggested_type": "temporary",
                "suggested_retention_days": 30,
            },
        )

        result = self.lifecycle.process_response(
            "yes"
        )

        self.assertEqual(
            result["status"],
            "saved",
        )

        memories = self.store.all()

        self.assertEqual(
            len(memories),
            1,
        )

        self.assertEqual(
            memories[0]["memory_type"],
            MEMORY_TYPE_PERMANENT,
        )

        self.assertFalse(
            self.lifecycle.has_pending_memory()
        )

    def test_no_rejects_memory(self):
        self.lifecycle.request_approval(
            "I prefer window seats."
        )

        result = self.lifecycle.process_response(
            "no"
        )

        self.assertEqual(
            result["status"],
            "rejected",
        )

        self.assertEqual(
            self.store.all(),
            [],
        )

        self.assertFalse(
            self.lifecycle.has_pending_memory()
        )

    def test_explicit_retention_overrides_recommendation(self):
        self.lifecycle.request_approval(
            "I am working on Project Apollo.",
            recommendation={
                "worth_remembering": True,
                "suggested_type": "temporary",
                "suggested_retention_days": 30,
            },
        )

        result = self.lifecycle.process_response(
            "keep it for 7 days"
        )

        self.assertEqual(
            result["status"],
            "saved",
        )

        memory = result["memory"]

        self.assertEqual(
            memory["memory_type"],
            MEMORY_TYPE_TEMPORARY,
        )

        self.assertIsNotNone(
            memory["expires_at"]
        )

    def test_question_does_not_save_memory(self):
        recommendation = {
            "worth_remembering": True,
            "suggested_type": "temporary",
            "suggested_retention_days": 30,
        }

        self.lifecycle.request_approval(
            "I prefer window seats.",
            recommendation=recommendation,
        )

        result = self.lifecycle.process_response(
            "how long are you saving it?"
        )

        self.assertEqual(
            result["status"],
            "question",
        )

        self.assertEqual(
            result["recommendation"],
            recommendation,
        )

        self.assertEqual(
            self.store.all(),
            [],
        )

        self.assertTrue(
            self.lifecycle.has_pending_memory()
        )

    def test_unclear_keeps_pending_memory(self):
        self.lifecycle.request_approval(
            "I prefer window seats."
        )

        result = self.lifecycle.process_response(
            "maybe"
        )

        self.assertEqual(
            result["status"],
            "unclear",
        )

        self.assertTrue(
            self.lifecycle.has_pending_memory()
        )

        self.assertEqual(
            self.store.all(),
            [],
        )

    def test_permanent_request(self):
        self.lifecycle.request_approval(
            "I prefer window seats.",
            recommendation={
                "worth_remembering": True,
                "suggested_type": "temporary",
                "suggested_retention_days": 30,
            },
        )

        result = self.lifecycle.process_response(
            "make it permanent"
        )

        self.assertEqual(
            result["status"],
            "saved",
        )

        self.assertEqual(
            result["memory"]["memory_type"],
            MEMORY_TYPE_PERMANENT,
        )


if __name__ == "__main__":
    unittest.main()