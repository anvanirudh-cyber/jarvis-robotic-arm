import unittest

from src.memory.memory_approval_parser import (
    MemoryApprovalParser,
    DECISION_APPROVE,
    DECISION_MODIFY,
    DECISION_QUESTION,
    DECISION_REJECT,
    DECISION_UNKNOWN,
)


class TestMemoryApprovalParser(unittest.TestCase):

    def setUp(self):
        self.parser = MemoryApprovalParser()

    def test_yes_is_approve(self):
        result = self.parser.parse("yes")

        self.assertEqual(
            result["decision"],
            DECISION_APPROVE,
        )

    def test_no_is_reject(self):
        result = self.parser.parse("no")

        self.assertEqual(
            result["decision"],
            DECISION_REJECT,
        )

    def test_thirty_days_is_modify(self):
        result = self.parser.parse(
            "keep it for 30 days"
        )

        self.assertEqual(
            result["decision"],
            DECISION_MODIFY,
        )

        self.assertEqual(
            result["retention"],
            "30_days",
        )

    def test_seven_days_is_modify(self):
        result = self.parser.parse(
            "7 days"
        )

        self.assertEqual(
            result["decision"],
            DECISION_MODIFY,
        )

        self.assertEqual(
            result["retention"],
            "7_days",
        )

    def test_week_is_modify(self):
        result = self.parser.parse(
            "for a week"
        )

        self.assertEqual(
            result["decision"],
            DECISION_MODIFY,
        )

        self.assertEqual(
            result["retention"],
            "1_weeks",
        )

    def test_two_weeks_is_modify(self):
        result = self.parser.parse(
            "2 weeks"
        )

        self.assertEqual(
            result["decision"],
            DECISION_MODIFY,
        )

        self.assertEqual(
            result["retention"],
            "2_weeks",
        )

    def test_permanent_is_modify(self):
        result = self.parser.parse(
            "make it permanent"
        )

        self.assertEqual(
            result["decision"],
            DECISION_MODIFY,
        )

        self.assertEqual(
            result["retention"],
            "permanent",
        )

    def test_how_long_question_is_question(self):
        result = self.parser.parse(
            "how long are you saving it for now"
        )

        self.assertEqual(
            result["decision"],
            DECISION_QUESTION,
        )

        self.assertIsNone(
            result["retention"]
        )

    def test_how_long_will_you_remember_is_question(self):
        result = self.parser.parse(
            "how long will you remember this?"
        )

        self.assertEqual(
            result["decision"],
            DECISION_QUESTION,
        )

    def test_recommendation_question_is_question(self):
        result = self.parser.parse(
            "what do you recommend?"
        )

        self.assertEqual(
            result["decision"],
            DECISION_QUESTION,
        )

    def test_unclear_is_unknown(self):
        result = self.parser.parse(
            "maybe"
        )

        self.assertEqual(
            result["decision"],
            DECISION_UNKNOWN,
        )

    def test_empty_is_unknown(self):
        result = self.parser.parse("")

        self.assertEqual(
            result["decision"],
            DECISION_UNKNOWN,
        )


if __name__ == "__main__":
    unittest.main()