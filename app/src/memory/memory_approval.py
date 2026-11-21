from dataclasses import dataclass
from enum import Enum


class ApprovalStatus(Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


@dataclass
class MemoryApproval:
    """
    Holds a memory recommendation while waiting for
    the user's final decision.

    This class does not save anything to MemoryStore.
    """

    text: str
    importance: str
    retention: str
    status: ApprovalStatus = ApprovalStatus.PENDING

    def approve(self):
        """Approve the recommendation using its suggested retention."""
        self.status = ApprovalStatus.APPROVED

    def reject(self):
        """Reject the recommendation."""
        self.status = ApprovalStatus.REJECTED

    def approve_with_retention(self, retention):
        """
        Approve the recommendation while changing
        the retention period.
        """
        self.retention = retention
        self.status = ApprovalStatus.APPROVED

    @property
    def is_pending(self):
        return self.status == ApprovalStatus.PENDING

    @property
    def is_approved(self):
        return self.status == ApprovalStatus.APPROVED

    @property
    def is_rejected(self):
        return self.status == ApprovalStatus.REJECTED