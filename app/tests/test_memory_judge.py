import json
import unittest
from unittest.mock import Mock

from src.memory.memory_judge import (
    MemoryJudge,
    MEMORY_TYPE_PERMANENT,
    MEMORY_TYPE_TEMPORARY,
)


class TestMemoryJudge(unittest.TestCase):

    def _response(self, payload):
        response = Mock()
        response.message = Mock()
        response.message.content = json.dumps(
            payload
        )
        response.eval_count = 10
        response.prompt_eval_count = 20
        return response

    def test_recommends_temporary_memory(self):
        client = Mock()

        client.chat.return_value = self._response(
            {
                "worth_remembering": True,
                "suggested_type": MEMORY_TYPE_TEMPORARY,
                "suggested_retention_days": 30,
                "memory_text": (
                    "User is currently looking for a home."
                ),
                "reason": (
                    "This may be useful during the "
                    "user's current search."
                ),
            }
        )

        judge = MemoryJudge(
            client=client,
        )

        result = judge.judge(
            "User: I am currently looking for a home."
        )

        self.assertTrue(
            result["worth_remembering"]
        )
        self.assertEqual(
            result["suggested_type"],
            MEMORY_TYPE_TEMPORARY,
        )
        self.assertEqual(
            result["suggested_retention_days"],
            30,
        )
        self.assertEqual(
            result["memory_text"],
            "User is currently looking for a home.",
        )

        client.chat.assert_called_once()

        call = client.chat.call_args

        self.assertEqual(
            call.kwargs["think"],
            False,
        )

    def test_recommends_permanent_memory_without_retention(self):
        client = Mock()

        client.chat.return_value = self._response(
            {
                "worth_remembering": True,
                "suggested_type": MEMORY_TYPE_PERMANENT,
                "suggested_retention_days": None,
                "memory_text": (
                    "User prefers scenic routes when traveling."
                ),
                "reason": (
                    "This is a stable user preference."
                ),
            }
        )

        judge = MemoryJudge(
            client=client,
        )

        result = judge.judge(
            "User: I prefer scenic routes when traveling."
        )

        self.assertTrue(
            result["worth_remembering"]
        )
        self.assertEqual(
            result["suggested_type"],
            MEMORY_TYPE_PERMANENT,
        )
        self.assertIsNone(
            result["suggested_retention_days"]
        )

    def test_rejects_unimportant_conversation(self):
        client = Mock()

        client.chat.return_value = self._response(
            {
                "worth_remembering": False,
                "suggested_type": None,
                "suggested_retention_days": None,
                "memory_text": None,
                "reason": (
                    "This is casual conversation."
                ),
            }
        )

        judge = MemoryJudge(
            client=client,
        )

        result = judge.judge(
            "User: Hello.\n"
            "Assistant: Hello, how can I help?"
        )

        self.assertFalse(
            result["worth_remembering"]
        )
        self.assertIsNone(
            result["suggested_type"]
        )
        self.assertIsNone(
            result["suggested_retention_days"]
        )

    def test_accepts_conversation_message_list(self):
        client = Mock()

        client.chat.return_value = self._response(
            {
                "worth_remembering": True,
                "suggested_type": MEMORY_TYPE_TEMPORARY,
                "suggested_retention_days": 7,
                "memory_text": (
                    "User is planning a trip."
                ),
                "reason": (
                    "The plan may be useful over the next week."
                ),
            }
        )

        judge = MemoryJudge(
            client=client,
        )

        result = judge.judge(
            [
                {
                    "role": "user",
                    "content": (
                        "I am planning a trip next week."
                    ),
                },
                {
                    "role": "assistant",
                    "content": (
                        "I can help you plan it."
                    ),
                },
            ]
        )

        self.assertTrue(
            result["worth_remembering"]
        )

        call = client.chat.call_args

        messages = call.kwargs["messages"]

        self.assertEqual(
            messages[0]["role"],
            "system",
        )
        self.assertIn(
            "JARVIS Memory Judge",
            messages[0]["content"],
        )

        self.assertIn(
            "user: I am planning a trip next week.",
            messages[1]["content"],
        )

    def test_rejects_empty_conversation(self):
        judge = MemoryJudge(
            client=Mock()
        )

        with self.assertRaises(
            ValueError
        ):
            judge.judge("   ")

    def test_rejects_invalid_memory_type(self):
        client = Mock()

        client.chat.return_value = self._response(
            {
                "worth_remembering": True,
                "suggested_type": "invalid",
                "suggested_retention_days": 30,
                "memory_text": "Something useful.",
                "reason": "Useful information.",
            }
        )

        judge = MemoryJudge(
            client=client,
        )

        with self.assertRaises(
            ValueError
        ):
            judge.judge(
                "User: Something useful."
            )

    def test_rejects_permanent_memory_with_retention(self):
        client = Mock()

        client.chat.return_value = self._response(
            {
                "worth_remembering": True,
                "suggested_type": MEMORY_TYPE_PERMANENT,
                "suggested_retention_days": 30,
                "memory_text": "A permanent fact.",
                "reason": "Stable information.",
            }
        )

        judge = MemoryJudge(
            client=client,
        )

        with self.assertRaises(
            ValueError
        ):
            judge.judge(
                "User: A permanent fact."
            )

    def test_rejects_temporary_memory_without_retention(self):
        client = Mock()

        client.chat.return_value = self._response(
            {
                "worth_remembering": True,
                "suggested_type": MEMORY_TYPE_TEMPORARY,
                "suggested_retention_days": None,
                "memory_text": "Temporary information.",
                "reason": "Useful temporarily.",
            }
        )

        judge = MemoryJudge(
            client=client,
        )

        with self.assertRaises(
            ValueError
        ):
            judge.judge(
                "User: Temporary information."
            )

    def test_judge_does_not_write_to_memory_store(self):
        client = Mock()

        client.chat.return_value = self._response(
            {
                "worth_remembering": True,
                "suggested_type": MEMORY_TYPE_TEMPORARY,
                "suggested_retention_days": 30,
                "memory_text": "User likes hiking.",
                "reason": "Potentially useful preference.",
            }
        )

        judge = MemoryJudge(
            client=client,
        )

        result = judge.judge(
            "User: I like hiking."
        )

        self.assertTrue(
            result["worth_remembering"]
        )

        # MemoryJudge has no storage dependency and therefore
        # cannot silently save anything.
        self.assertFalse(
            hasattr(
                judge,
                "memory_store",
            )
        )


if __name__ == "__main__":
    unittest.main()