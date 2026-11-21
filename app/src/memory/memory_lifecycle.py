from datetime import datetime, timedelta, timezone

from src.memory.memory_approval_parser import (
    MemoryApprovalParser,
)
from src.memory.memory_store import (
    MEMORY_TYPE_PERMANENT,
    MEMORY_TYPE_TEMPORARY,
    MemoryStore,
)


class MemoryLifecycleManager:
    """
    Coordinates the complete memory approval lifecycle.

    The AI may recommend whether something should be remembered
    and how long it should be retained.

    The user always makes the final decision.

    Important behavior:

    - The AI recommendation is only a recommendation.
    - "yes" explicitly approves permanent memory.
    - An explicit duration from the user overrides everything.
    - "permanent" / "forever" explicitly requests permanent memory.
    - "no" rejects the memory.
    - Questions about retention keep the approval pending.
    """

    def __init__(
        self,
        store,
        approval_parser=None,
    ):
        self.store = store

        self.approval_parser = (
            approval_parser
            or MemoryApprovalParser()
        )

        self.pending_memory = None

    def request_approval(
        self,
        text,
        recommendation=None,
    ):
        """
        Store a memory candidate while waiting for explicit
        user approval.

        No memory is written here.
        """

        text = text.strip()

        if not text:
            raise ValueError(
                "Memory text cannot be empty."
            )

        self.pending_memory = {
            "text": text,
            "recommendation": recommendation,
        }

        return self.pending_memory

    def has_pending_memory(self):
        return self.pending_memory is not None

    def get_pending_memory(self):
        return self.pending_memory

    def process_response(self, message):
        """
        Process the user's response to a memory approval request.

        The user can:

        - approve the memory permanently with "yes"
        - reject the memory
        - specify a different retention period
        - explicitly request permanent retention
        - ask how long the memory will be retained

        The AI recommendation never overrides an explicit
        user decision.
        """

        if not self.has_pending_memory():
            return {
                "status": "no_pending_memory",
                "memory": None,
            }

        decision = self.approval_parser.parse(
            message
        )

        decision_type = decision["decision"]
        retention = decision["retention"]

        if decision_type == "unknown":
            return {
                "status": "unclear",
                "memory": None,
                "decision": decision,
            }

        pending = self.pending_memory

        # ---------------------------------------------------------
        # User asked a question.
        #
        # Do not save or discard anything. The pending memory
        # remains available for the next response.
        # ---------------------------------------------------------
        if decision_type == "question":
            return {
                "status": "question",
                "memory": None,
                "recommendation": pending["recommendation"],
                "decision": decision,
            }

        # ---------------------------------------------------------
        # User rejected the memory.
        # ---------------------------------------------------------
        if decision_type == "reject":
            self.pending_memory = None

            return {
                "status": "rejected",
                "memory": None,
                "decision": decision,
            }

        # ---------------------------------------------------------
        # User explicitly approved.
        #
        # "yes" means the user has made the final decision to
        # save the memory permanently.
        #
        # The AI recommendation is NOT used here.
        # ---------------------------------------------------------
        if decision_type == "approve":
            memory = self._save_permanently(
                pending["text"]
            )

            self.pending_memory = None

            return {
                "status": "saved",
                "memory": memory,
                "decision": decision,
            }

        # ---------------------------------------------------------
        # User explicitly supplied a retention period.
        #
        # This is always honored over the AI recommendation.
        # ---------------------------------------------------------
        if decision_type == "modify":
            memory = self._save_with_retention(
                pending["text"],
                retention,
            )

            self.pending_memory = None

            return {
                "status": "saved",
                "memory": memory,
                "decision": decision,
            }

        return {
            "status": "unclear",
            "memory": None,
            "decision": decision,
        }

    def _save_permanently(self, text):
        """
        Save a memory permanently.

        This represents an explicit user approval such as:

            yes
            remember it
            save it
            sure
            okay
        """

        return self.store.add(
            text,
            memory_type=MEMORY_TYPE_PERMANENT,
        )

    def _save_approved_memory(
        self,
        text,
        recommendation,
    ):
        """
        Backward-compatible helper for callers that may still
        use this method.

        Explicit user approval is intentionally permanent.

        The AI recommendation must not determine the user's final
        retention decision.
        """

        return self._save_permanently(text)

    def _save_with_retention(
        self,
        text,
        retention,
    ):
        if retention == "permanent":
            return self.store.add(
                text,
                memory_type=MEMORY_TYPE_PERMANENT,
            )

        expires_at = self._calculate_expiration(
            retention
        )

        return self.store.add(
            text,
            memory_type=MEMORY_TYPE_TEMPORARY,
            expires_at=expires_at,
        )

    def _save_with_days(
        self,
        text,
        days,
    ):
        expires_at = (
            datetime.now(timezone.utc)
            + timedelta(days=days)
        )

        return self.store.add(
            text,
            memory_type=MEMORY_TYPE_TEMPORARY,
            expires_at=expires_at.isoformat(),
        )

    def _calculate_expiration(
        self,
        retention,
    ):
        """
        Convert a parser retention value such as:

            7_days
            30_days
            3_months
            1_year

        into an expiration timestamp.

        Months are represented as 30 days and years as 365 days
        to keep the retention model deterministic.
        """

        if retention == "permanent":
            raise ValueError(
                "Permanent memories do not expire."
            )

        parts = retention.split(
            "_",
            maxsplit=1,
        )

        if len(parts) != 2:
            raise ValueError(
                f"Unsupported retention: {retention}"
            )

        amount, unit = parts

        amount = int(amount)

        if amount <= 0:
            raise ValueError(
                "Retention amount must be greater than zero."
            )

        now = datetime.now(
            timezone.utc
        )

        if unit == "days":
            expiration = (
                now
                + timedelta(
                    days=amount
                )
            )

        elif unit == "weeks":
            expiration = (
                now
                + timedelta(
                    weeks=amount
                )
            )

        elif unit == "months":
            expiration = (
                now
                + timedelta(
                    days=30 * amount
                )
            )

        elif unit == "years":
            expiration = (
                now
                + timedelta(
                    days=365 * amount
                )
            )

        else:
            raise ValueError(
                f"Unsupported retention: {retention}"
            )

        return expiration.isoformat()