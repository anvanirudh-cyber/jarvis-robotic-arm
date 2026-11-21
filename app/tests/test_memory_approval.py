import unittest

from src.memory.memory_approval import (
    ApprovalStatus,
    MemoryApproval,
)


class TestMemoryApproval(unittest.TestCase):

    def test_new_approval_is_pending(self):
        approval = MemoryApproval(
            text="I prefer aisle seats.",
            importance="medium",
            retention="1_year",
        )

        self.assertEqual(
            approval.status,
            ApprovalStatus.PENDING,
        )

        self.assertTrue(
            approval.is_pending
        )

        self.assertFalse(
            approval.is_approved
        )

        self.assertFalse(
            approval.is_rejected
        )

    def test_approve_uses_suggested_retention(self):
        approval = MemoryApproval(
            text="I prefer aisle seats.",
            importance="medium",
            retention="1_year",
        )

        approval.approve()

        self.assertEqual(
            approval.status,
            ApprovalStatus.APPROVED,
        )

        self.assertEqual(
            approval.retention,
            "1_year",
        )

        self.assertTrue(
            approval.is_approved
        )

    def test_reject(self):
        approval = MemoryApproval(
            text="I prefer aisle seats.",
            importance="medium",
            retention="1_year",
        )

        approval.reject()

        self.assertEqual(
            approval.status,
            ApprovalStatus.REJECTED,
        )

        self.assertTrue(
            approval.is_rejected
        )

        self.assertFalse(
            approval.is_approved
        )

    def test_approve_with_different_retention(self):
        approval = MemoryApproval(
            text="I am planning a trip.",
            importance="medium",
            retention="30_days",
        )

        approval.approve_with_retention(
            "90_days"
        )

        self.assertEqual(
            approval.status,
            ApprovalStatus.APPROVED,
        )

        self.assertEqual(
            approval.retention,
            "90_days",
        )

    def test_can_make_memory_permanent(self):
        approval = MemoryApproval(
            text="I prefer Indian restaurants.",
            importance="high",
            retention="1_year",
        )

        approval.approve_with_retention(
            "permanent"
        )

        self.assertTrue(
            approval.is_approved
        )

        self.assertEqual(
            approval.retention,
            "permanent",
        )

    def test_approval_does_not_change_text(self):
        approval = MemoryApproval(
            text="I prefer scenic routes.",
            importance="high",
            retention="permanent",
        )

        approval.approve()

        self.assertEqual(
            approval.text,
            "I prefer scenic routes.",
        )


if __name__ == "__main__":
    unittest.main()