import json
import unittest
from unittest.mock import Mock

from src.memory.memory_decision import (
    MEMORY_DECISION_MODEL,
    MemoryDecision,
)


class FakeResponse:
    def __init__(self, content):
        self.message = Mock()
        self.message.content = content


class TestMemoryDecision(unittest.TestCase):

    def setUp(self):
        self.client = Mock()
        self.decision = MemoryDecision(
            client=self.client
        )

    def test_recommends_memory(self):
        self.client.chat.return_value = (
            FakeResponse(
                json.dumps(
                    {
                        "should_remember": True,
                        "importance": "high",
                        "retention": "permanent",
                    }
                )
            )
        )

        result = self.decision.decide(
            "I prefer aisle seats when I fly."
        )

        self.assertEqual(
            result,
            {
                "should_remember": True,
                "importance": "high",
                "retention": "permanent",
            },
        )

        self.client.chat.assert_called_once()

        call_kwargs = (
            self.client.chat.call_args.kwargs
        )

        self.assertEqual(
            call_kwargs["model"],
            MEMORY_DECISION_MODEL,
        )

    def test_recommends_no_memory(self):
        self.client.chat.return_value = (
            FakeResponse(
                json.dumps(
                    {
                        "should_remember": False,
                        "importance": "low",
                        "retention": "none",
                    }
                )
            )
        )

        result = self.decision.decide(
            "What time is it?"
        )

        self.assertFalse(
            result["should_remember"]
        )

        self.assertEqual(
            result["retention"],
            "none",
        )

    def test_does_not_accept_invalid_json(self):
        self.client.chat.return_value = (
            FakeResponse("not valid json")
        )

        with self.assertRaises(ValueError):
            self.decision.decide(
                "I prefer aisle seats."
            )

    def test_rejects_invalid_importance(self):
        self.client.chat.return_value = (
            FakeResponse(
                json.dumps(
                    {
                        "should_remember": True,
                        "importance": "extreme",
                        "retention": "permanent",
                    }
                )
            )
        )

        with self.assertRaises(ValueError):
            self.decision.decide(
                "I prefer aisle seats."
            )

    def test_rejects_inconsistent_no_memory_decision(
        self,
    ):
        self.client.chat.return_value = (
            FakeResponse(
                json.dumps(
                    {
                        "should_remember": False,
                        "importance": "low",
                        "retention": "30_days",
                    }
                )
            )
        )

        with self.assertRaises(ValueError):
            self.decision.decide(
                "Thanks."
            )

    def test_rejects_empty_message(self):
        with self.assertRaises(ValueError):
            self.decision.decide("")

        self.client.chat.assert_not_called()


if __name__ == "__main__":
    unittest.main()