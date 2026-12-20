import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from src.memory.memory_handler import MemoryHandler
from src.memory.memory_judge import MemoryJudge
from src.memory.memory_lifecycle import MemoryLifecycleManager
from src.memory.memory_manager import MemoryManager
from src.memory.memory_retriever import MemoryRetriever
from src.memory.memory_store import (
    MEMORY_TYPE_PERMANENT,
    MEMORY_TYPE_TEMPORARY,
    MemoryStore,
)


class FakeMemoryJudge:
    """Deterministic judge used to test the lifecycle without inference."""

    def __init__(self, recommendation):
        self.recommendation = recommendation
        self.calls = []

    def judge(self, candidate):
        self.calls.append(candidate)
        return self.recommendation


class TestMemoryEndToEnd(unittest.TestCase):
    """
    End-to-end tests for the memory flow:

        candidate
          -> judge recommendation
          -> approval prompt
          -> user decision
          -> lifecycle
          -> MemoryStore
          -> retrieval
          -> context
          -> forget

    These tests deliberately avoid a live LLM so that memory behavior
    remains deterministic and fast.
    """

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()

        self.file_path = (
            Path(self.temp_dir.name)
            / "memories.json"
        )

        self.store = MemoryStore(
            self.file_path
        )

        self.manager = MemoryManager(
            self.store
        )

        self.retriever = MemoryRetriever(
            self.store
        )

        self.lifecycle = MemoryLifecycleManager(
            self.store
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def build_handler(self, recommendation):
        self.judge = FakeMemoryJudge(
            recommendation
        )

        return MemoryHandler(
            memory_manager=self.manager,
            memory_retriever=self.retriever,
            memory_judge=self.judge,
            memory_lifecycle=self.lifecycle,
        )

    def test_permanent_memory_full_lifecycle(self):
        handler = self.build_handler(
            {
                "worth_remembering": True,
                "suggested_type": "permanent",
                "suggested_retention_days": None,
            }
        )

        # 1. User provides a memory candidate.
        response = handler.handle_message(
            "I prefer scenic routes when traveling."
        )

        self.assertIsNotNone(response)
        self.assertIn(
            "remember",
            response.text.lower(),
        )
        self.assertTrue(
            self.lifecycle.has_pending_memory()
        )
        self.assertEqual(
            self.store.all(),
            [],
        )

        # 2. User explicitly approves.
        response = handler.handle_message(
            "yes"
        )

        self.assertIn(
            "permanently",
            response.text.lower(),
        )

        memories = self.store.all()

        self.assertEqual(
            len(memories),
            1,
        )
        self.assertEqual(
            memories[0]["text"],
            "I prefer scenic routes when traveling.",
        )
        self.assertEqual(
            memories[0]["memory_type"],
            MEMORY_TYPE_PERMANENT,
        )
        self.assertIsNone(
            memories[0]["expires_at"]
        )
        self.assertFalse(
            self.lifecycle.has_pending_memory()
        )

        # 3. The approved memory is retrievable.
        results = self.retriever.retrieve(
            "What kind of routes do I prefer when traveling?"
        )

        self.assertEqual(
            len(results),
            1,
        )
        self.assertEqual(
            results[0]["text"],
            "I prefer scenic routes when traveling.",
        )

        # 4. The memory can be converted into prompt context.
        context = handler.build_context(
            "What kind of routes do I prefer when traveling?"
        )

        self.assertIsNotNone(context)
        self.assertIn(
            "I prefer scenic routes when traveling.",
            context,
        )
        self.assertNotIn(
            "memory system",
            context.lower(),
        )

        # 5. The memory can be forgotten.
        deleted = self.manager.forget(
            "I prefer scenic routes when traveling."
        )

        self.assertTrue(deleted)
        self.assertEqual(
            self.store.all(),
            [],
        )
        self.assertEqual(
            self.retriever.retrieve(
                "What kind of routes do I prefer when traveling?"
            ),
            [],
        )

    def test_rejected_memory_never_reaches_store_or_retriever(self):
        handler = self.build_handler(
            {
                "worth_remembering": True,
                "suggested_type": "permanent",
                "suggested_retention_days": None,
            }
        )

        handler.handle_message(
            "I prefer window seats."
        )

        self.assertTrue(
            self.lifecycle.has_pending_memory()
        )

        response = handler.handle_message(
            "no"
        )

        self.assertIn(
            "won't save",
            response.text.lower(),
        )

        self.assertEqual(
            self.store.all(),
            [],
        )
        self.assertEqual(
            self.retriever.retrieve(
                "Which seats do I prefer?"
            ),
            [],
        )
        self.assertFalse(
            self.lifecycle.has_pending_memory()
        )

    def test_retention_question_preserves_pending_memory(self):
        recommendation = {
            "worth_remembering": True,
            "suggested_type": "temporary",
            "suggested_retention_days": 30,
        }

        handler = self.build_handler(
            recommendation
        )

        handler.handle_message(
            "I am working on Project Apollo."
        )

        question_response = handler.handle_message(
            "How long will you remember it?"
        )

        self.assertIn(
            "30 days",
            question_response.text,
        )

        self.assertTrue(
            self.lifecycle.has_pending_memory()
        )
        self.assertEqual(
            self.store.all(),
            [],
        )

        # The user can still make a decision after asking the question.
        save_response = handler.handle_message(
            "7 days"
        )

        self.assertIn(
            "requested period",
            save_response.text.lower(),
        )

        memories = self.store.all()

        self.assertEqual(
            len(memories),
            1,
        )
        self.assertEqual(
            memories[0]["memory_type"],
            MEMORY_TYPE_TEMPORARY,
        )
        self.assertIsNotNone(
            memories[0]["expires_at"]
        )
        self.assertFalse(
            self.lifecycle.has_pending_memory()
        )

    def test_explicit_retention_overrides_ai_recommendation_end_to_end(self):
        handler = self.build_handler(
            {
                "worth_remembering": True,
                "suggested_type": "temporary",
                "suggested_retention_days": 30,
            }
        )

        handler.handle_message(
            "I am traveling to Portland for a week."
        )

        response = handler.handle_message(
            "keep it for 1 year"
        )

        self.assertIn(
            "requested period",
            response.text.lower(),
        )

        memory = self.store.all()[0]

        self.assertEqual(
            memory["memory_type"],
            MEMORY_TYPE_TEMPORARY,
        )

        expires_at = datetime.fromisoformat(
            memory["expires_at"]
        )

        now = datetime.now(
            timezone.utc
        )

        remaining = expires_at - now

        self.assertGreater(
            remaining,
            timedelta(days=364),
        )
        self.assertLess(
            remaining,
            timedelta(days=366),
        )

    def test_judge_can_suppress_memory_prompt(self):
        handler = self.build_handler(
            {
                "worth_remembering": False,
                "suggested_type": None,
                "suggested_retention_days": None,
            }
        )

        response = handler.handle_message(
            "I had coffee this morning."
        )

        self.assertIsNone(response)
        self.assertEqual(
            self.store.all(),
            [],
        )
        self.assertFalse(
            self.lifecycle.has_pending_memory()
        )
        self.assertEqual(
            self.judge.calls,
            ["I had coffee this morning."],
        )

    def test_unclear_response_keeps_pending_memory(self):
        handler = self.build_handler(
            {
                "worth_remembering": True,
                "suggested_type": "permanent",
                "suggested_retention_days": None,
            }
        )

        handler.handle_message(
            "I prefer aisle seats."
        )

        response = handler.handle_message(
            "maybe"
        )

        self.assertIn(
            "yes",
            response.text.lower(),
        )
        self.assertIn(
            "no",
            response.text.lower(),
        )
        self.assertTrue(
            self.lifecycle.has_pending_memory()
        )
        self.assertEqual(
            self.store.all(),
            [],
        )

        # Pending state must still accept a valid decision.
        handler.handle_message(
            "yes"
        )

        self.assertEqual(
            len(self.store.all()),
            1,
        )


if __name__ == "__main__":
    unittest.main()
