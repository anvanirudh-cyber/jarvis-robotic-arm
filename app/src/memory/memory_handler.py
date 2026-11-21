
from src.ai.ai_response import AIResponse


class MemoryHandler:
    """
    Coordinates memory detection, AI recommendations, user
    approval, and memory retrieval.

    The AI may recommend memory retention.

    The user always makes the final decision.
    """

    def __init__(
        self,
        memory_manager=None,
        memory_retriever=None,
        memory_judge=None,
        memory_lifecycle=None,
    ):
        self.memory_manager = memory_manager
        self.memory_retriever = memory_retriever
        self.memory_judge = memory_judge
        self.memory_lifecycle = memory_lifecycle

    def handle_message(self, message):
        if self.memory_lifecycle is not None:
            return self._handle_lifecycle_message(
                message
            )

        if self.memory_manager is None:
            return None

        if self.memory_manager.has_pending():
            return self._handle_confirmation(
                message
            )

        candidate = (
            self.memory_manager.detect_candidate(
                message
            )
        )

        if candidate:
            return AIResponse(
                text=(
                    self.memory_manager.request_confirmation(
                        candidate
                    )
                ),
                metadata={
                    "response_time_ms": 0
                },
            )

        return None

    def _handle_lifecycle_message(
        self,
        message,
    ):
        if self.memory_lifecycle.has_pending_memory():
            result = (
                self.memory_lifecycle.process_response(
                    message
                )
            )

            return self._response_from_lifecycle_result(
                result
            )

        candidate = None

        if self.memory_manager is not None:
            candidate = (
                self.memory_manager.detect_candidate(
                    message
                )
            )

        if not candidate:
            return None

        recommendation = None

        if self.memory_judge is not None:
            try:
                recommendation = (
                    self.memory_judge.judge(
                        candidate
                    )
                )

            except Exception:
                # A memory-judge failure must never prevent
                # JARVIS from continuing to work.
                recommendation = None

        # The small AI decides whether the information is
        # worth proposing as memory.
        #
        # It does NOT make the final decision.
        if (
            recommendation is not None
            and not recommendation.get(
                "worth_remembering",
                False,
            )
        ):
            return None

        pending = (
            self.memory_lifecycle.request_approval(
                candidate,
                recommendation=recommendation,
            )
        )

        return AIResponse(
            text=self._approval_prompt(
                pending
            ),
            metadata={
                "response_time_ms": 0,
                "memory_recommendation": (
                    recommendation
                ),
            },
        )

    def _approval_prompt(
        self,
        pending,
    ):
        """
        Explain the AI recommendation before asking for approval.

        The user should always know the proposed retention period
        before deciding whether to save the memory.
        """

        text = pending["text"]

        recommendation = pending.get(
            "recommendation"
        )

        if not recommendation:
            return (
                "Sir, I wasn't able to determine a recommended "
                "retention period. Would you like me to remember "
                f"this permanently: {text}?"
            )

        suggested_type = recommendation.get(
            "suggested_type"
        )

        suggested_days = recommendation.get(
            "suggested_retention_days"
        )

        if suggested_type == "permanent":
            return (
                "Sir, I recommend remembering this permanently: "
                f"{text} "
                "Would you like me to remember it permanently?"
            )

        if suggested_days:
            duration = self._format_duration(
                suggested_days
            )

            return (
                "Sir, I recommend remembering this for "
                f"{duration}: {text} "
                f"Would you like me to remember it for "
                f"{duration}?"
            )

        return (
            "Sir, I recommend remembering this: "
            f"{text} "
            "Would you like me to remember it?"
        )

    def _response_from_lifecycle_result(
        self,
        result,
    ):
        status = result.get(
            "status"
        )

        if status == "saved":
            memory = result.get(
                "memory"
            )

            if (
                memory
                and memory.get(
                    "memory_type"
                ) == "permanent"
            ):
                text = (
                    "Got it, Sir. I'll remember that permanently."
                )

            else:
                text = (
                    "Got it, Sir. I'll remember that for "
                    f"{self._memory_duration_text(memory)}."
                )

            return AIResponse(
                text=text,
                metadata={
                    "response_time_ms": 0,
                    "memory_result": result,
                },
            )

        if status == "rejected":
            return AIResponse(
                text=(
                    "Understood, Sir. I won't save it."
                ),
                metadata={
                    "response_time_ms": 0,
                    "memory_result": result,
                },
            )

        if status == "question":
            recommendation = result.get(
                "recommendation"
            ) or {}

            suggested_type = recommendation.get(
                "suggested_type"
            )

            suggested_days = recommendation.get(
                "suggested_retention_days"
            )

            if suggested_type == "permanent":
                text = (
                    "I recommend keeping it permanently, Sir. "
                    "You can say yes, no, or specify a different "
                    "retention period."
                )

            elif suggested_days:
                duration = self._format_duration(
                    suggested_days
                )

                text = (
                    f"I recommend {duration}, Sir. "
                    "You can say yes, no, or specify a different "
                    "retention period."
                )

            else:
                text = (
                    "I don't have a recommended retention period, "
                    "Sir. You can say yes, no, or specify how long "
                    "you'd like me to remember it."
                )

            return AIResponse(
                text=text,
                metadata={
                    "response_time_ms": 0,
                    "memory_result": result,
                },
            )

        if status == "unclear":
            return AIResponse(
                text=(
                    "You can say yes, no, or specify how long "
                    "you'd like me to remember it."
                ),
                metadata={
                    "response_time_ms": 0,
                    "memory_result": result,
                },
            )

        return AIResponse(
            text=(
                "I didn't quite understand. You can say yes, "
                "no, or specify how long you'd like me to "
                "remember it."
            ),
            metadata={
                "response_time_ms": 0,
                "memory_result": result,
            },
        )

    def _format_duration(
        self,
        days,
    ):
        if days == 1:
            return "1 day"

        if days == 7:
            return "1 week"

        if days == 14:
            return "2 weeks"

        if days == 30:
            return "30 days"

        if days == 90:
            return "90 days"

        if days == 365:
            return "1 year"

        return f"{days} days"

    def _memory_duration_text(
        self,
        memory,
    ):
        if not memory:
            return "the requested period"

        memory_type = memory.get(
            "memory_type"
        )

        if memory_type == "permanent":
            return "permanently"

        expires_at = memory.get(
            "expires_at"
        )

        if not expires_at:
            return "the requested period"

        return "the requested period"

    def build_context(
        self,
        message,
    ):
        if self.memory_retriever is None:
            return None

        memories = (
            self.memory_retriever.retrieve(
                message
            )
        )

        if not memories:
            return None

        memory_lines = [
            f"- {memory['text']}"
            for memory in memories
        ]

        return (
            "Relevant information the user has previously "
            "approved for long-term memory:\n"
            + "\n".join(memory_lines)
            + "\n\nUse this information only when relevant "
            "to the current request.\n"
            "Apply the preference naturally without explicitly "
            "mentioning its source.\n"
            "Keep the response concise and direct.\n"
            "Do not add recommendations or extra details "
            "unless the user asks."
        )

    def _handle_confirmation(
        self,
        message,
    ):
        normalized = message.strip().lower()

        if normalized in {
            "yes",
            "y",
            "yes please",
            "remember it",
            "save it",
            "do it",
        }:
            self.memory_manager.confirm()

            return AIResponse(
                "Got it, Sir. I'll remember that.",
                {
                    "response_time_ms": 0
                },
            )

        if normalized in {
            "no",
            "n",
            "no thanks",
            "don't",
            "dont",
            "don't remember",
            "dont remember",
            "forget it",
        }:
            self.memory_manager.reject()

            return AIResponse(
                "Understood, Sir. I won't save it.",
                {
                    "response_time_ms": 0
                },
            )

        return AIResponse(
            (
                "Please answer yes or no. Would you like "
                "me to remember it?"
            ),
            {
                "response_time_ms": 0
            },
        )
