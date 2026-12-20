import json
import unittest
from unittest.mock import Mock

from src.memory.memory_decision import MemoryDecision


class TestMemoryDecision(unittest.TestCase):
    def setUp(self):
        self.adapter = Mock()
        self.decision = MemoryDecision(adapter=self.adapter)

    def test_recommends_memory(self):
        self.adapter.generate_json.return_value = json.dumps({
            "should_remember": True, "importance": "high", "retention": "permanent"
        })
        result = self.decision.decide("I prefer aisle seats when I fly.")
        self.assertEqual(result, {
            "should_remember": True, "importance": "high", "retention": "permanent"
        })
        messages, schema = self.adapter.generate_json.call_args.args[:2]
        self.assertEqual(messages[1]["content"], "I prefer aisle seats when I fly.")
        self.assertEqual(schema["type"], "object")

    def test_recommends_no_memory(self):
        self.adapter.generate_json.return_value = json.dumps({
            "should_remember": False, "importance": "low", "retention": "none"
        })
        result = self.decision.decide("What time is it?")
        self.assertFalse(result["should_remember"])
        self.assertEqual(result["retention"], "none")

    def test_does_not_accept_invalid_json(self):
        self.adapter.generate_json.return_value = "not valid json"
        with self.assertRaises(ValueError):
            self.decision.decide("I prefer aisle seats.")

    def test_rejects_invalid_importance(self):
        self.adapter.generate_json.return_value = json.dumps({
            "should_remember": True, "importance": "extreme", "retention": "permanent"
        })
        with self.assertRaises(ValueError):
            self.decision.decide("I prefer aisle seats.")

    def test_rejects_inconsistent_no_memory_decision(self):
        self.adapter.generate_json.return_value = json.dumps({
            "should_remember": False, "importance": "low", "retention": "30_days"
        })
        with self.assertRaises(ValueError):
            self.decision.decide("Thanks.")

    def test_rejects_empty_message(self):
        with self.assertRaises(ValueError):
            self.decision.decide("")
        self.adapter.generate_json.assert_not_called()


if __name__ == "__main__":
    unittest.main()
