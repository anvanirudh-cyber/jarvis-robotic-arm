import json
import logging
import time

from ollama import Client

from src.config import OLLAMA_HOST, OLLAMA_ROUTER_MODEL

logger = logging.getLogger(__name__)

MEMORY_TYPE_CONVERSATION = "conversation"
MEMORY_TYPE_TEMPORARY = "temporary"
MEMORY_TYPE_PERMANENT = "permanent"

VALID_MEMORY_TYPES = {
    MEMORY_TYPE_CONVERSATION,
    MEMORY_TYPE_TEMPORARY,
    MEMORY_TYPE_PERMANENT,
}

MEMORY_JUDGE_SYSTEM_PROMPT = """
You are the JARVIS Memory Judge.

Your ONLY job is to decide whether a piece of conversation contains
information that would be useful for JARVIS to remember in future
conversations.

You DO NOT save memories.
You DO NOT modify memories.
You DO NOT make the final decision.
You only make a recommendation for the user.

Return JSON only.

A useful memory may include:
- User preferences.
- User's ongoing plans or projects.
- Important decisions the user has made.
- Stable facts that would make JARVIS more helpful.
- Information that is likely to matter in future conversations.

Do NOT recommend remembering:
- Casual conversation.
- Greetings.
- Temporary small talk.
- Questions where the user did not provide useful personal information.
- Information that is obviously irrelevant to future assistance.
- Information that is only useful for answering the current question.

Memory type guidance:

"conversation":
    Use for ordinary conversation history that may be useful for
    short-term continuity. This is normally retained for a few days.

"temporary":
    Use when the information is useful for a limited period.
    Examples include an active trip, purchase, task, decision, or
    short-term plan.

"permanent":
    Use only when the information appears highly stable and
    genuinely useful over a long period.

IMPORTANT:
A "permanent" recommendation is only a recommendation.
The user MUST explicitly approve it before it becomes permanent.

For temporary or conversation memories, recommend a reasonable
retention period in days.

If the information is not worth remembering, return:

{"worth_remembering":false}

If it is worth remembering, return exactly this structure:

{
  "worth_remembering":true,
  "suggested_type":"temporary",
  "suggested_retention_days":30,
  "memory_text":"...",
  "reason":"..."
}

Rules:
- suggested_type must be one of:
  conversation
  temporary
  permanent
- suggested_retention_days must be a positive integer for
  conversation and temporary memories.
- For permanent memories, suggested_retention_days must be null.
- memory_text must be concise and describe the useful fact,
  preference, plan, or decision rather than copying the entire
  conversation.
- reason must briefly explain why the information may be useful.
- Never include information that was not present in the supplied
  conversation.
"""


class MemoryJudge:
    """
    Uses a small local Ollama model to recommend whether conversation
    content is worth remembering.

    MemoryJudge never writes to MemoryStore and never makes the final
    memory decision. The user must approve the recommendation.
    """

    def __init__(
        self,
        model_name=OLLAMA_ROUTER_MODEL,
        host=None,
        client=None,
        adapter=None,
    ):
        self.model_name = model_name
        self.adapter = adapter

        if client is not None:
            self.client = client
        else:
            configured_host = (
                host
                if host is not None
                else OLLAMA_HOST
            )
            self.client = Client(
                host=configured_host,
            )

    def judge(self, conversation):
        """
        Evaluate conversation content and return a structured
        recommendation.

        conversation may be:
        - a string containing conversation text, or
        - a list of conversation message dictionaries.
        """

        start = time.perf_counter()

        conversation_text = self._normalize_conversation(
            conversation
        )

        if not conversation_text:
            raise ValueError(
                "Conversation cannot be empty."
            )

        messages = [
            {
                "role": "system",
                "content": MEMORY_JUDGE_SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": (
                    "Evaluate the following conversation:\n\n"
                    + conversation_text
                ),
            },
        ]

        schema = {
            "type": "object",
            "properties": {
                "worth_remembering": {
                    "type": "boolean",
                },
                "suggested_type": {
                    "type": [
                        "string",
                        "null",
                    ],
                    "enum": [
                        MEMORY_TYPE_CONVERSATION,
                        MEMORY_TYPE_TEMPORARY,
                        MEMORY_TYPE_PERMANENT,
                        None,
                    ],
                },
                "suggested_retention_days": {
                    "type": [
                        "integer",
                        "null",
                    ],
                    "minimum": 1,
                },
                "memory_text": {
                    "type": [
                        "string",
                        "null",
                    ],
                },
                "reason": {
                    "type": [
                        "string",
                        "null",
                    ],
                },
            },
            "required": [
                "worth_remembering",
                "suggested_type",
                "suggested_retention_days",
                "memory_text",
                "reason",
            ],
            "additionalProperties": False,
        }

        if self.adapter is not None:
            content = self.adapter.generate_json(messages, schema, max_tokens=80)
            response = None
        else:
            response = self.client.chat(
                model=self.model_name,
                messages=messages,
                format=schema,
                think=False,
                keep_alive=-1,
                options={"num_ctx": 2048, "num_predict": 80},
            )
            content = response.message.content if response and response.message else ""

        elapsed_ms = (
            time.perf_counter() - start
        ) * 1000

        try:
            result = json.loads(content)
        except json.JSONDecodeError as exc:
            raise ValueError(
                "Memory judge returned invalid JSON: "
                f"{content!r}"
            ) from exc

        return self._validate_result(
            result,
            elapsed_ms,
        )

    def _normalize_conversation(
        self,
        conversation,
    ):
        if isinstance(conversation, str):
            return conversation.strip()

        if isinstance(conversation, list):
            messages = []

            for message in conversation:
                if not isinstance(message, dict):
                    continue

                role = message.get(
                    "role",
                    "unknown",
                )

                content = message.get(
                    "content",
                    "",
                )

                if content is None:
                    continue

                content = str(content).strip()

                if not content:
                    continue

                messages.append(
                    f"{role}: {content}"
                )

            return "\n".join(messages).strip()

        raise TypeError(
            "Conversation must be a string or list of messages."
        )

    def _validate_result(
        self,
        result,
        elapsed_ms,
    ):
        if not isinstance(result, dict):
            raise ValueError(
                "Memory judge result must be a JSON object."
            )

        worth_remembering = result.get(
            "worth_remembering"
        )

        if not isinstance(
            worth_remembering,
            bool,
        ):
            raise ValueError(
                "Memory judge returned an invalid "
                "worth_remembering value."
            )

        if not worth_remembering:
            return {
                "worth_remembering": False,
                "suggested_type": None,
                "suggested_retention_days": None,
                "memory_text": None,
                "reason": result.get("reason"),
                "latency_ms": round(
                    elapsed_ms,
                    2,
                ),
                "metadata": {
                    "model": self.model_name,
                },
            }

        memory_type = result.get(
            "suggested_type"
        )

        if memory_type not in VALID_MEMORY_TYPES:
            raise ValueError(
                "Memory judge returned an invalid memory type: "
                f"{memory_type!r}"
            )

        memory_text = result.get(
            "memory_text"
        )

        if (
            not isinstance(memory_text, str)
            or not memory_text.strip()
        ):
            raise ValueError(
                "Remembered information must contain "
                "non-empty memory_text."
            )

        reason = result.get(
            "reason"
        )

        if (
            not isinstance(reason, str)
            or not reason.strip()
        ):
            raise ValueError(
                "Remembered information must contain "
                "a non-empty reason."
            )

        retention_days = result.get(
            "suggested_retention_days"
        )

        if memory_type == MEMORY_TYPE_PERMANENT:
            if retention_days is not None:
                raise ValueError(
                    "Permanent memories cannot have "
                    "a retention period."
                )
        else:
            if (
                not isinstance(
                    retention_days,
                    int,
                )
                or isinstance(
                    retention_days,
                    bool,
                )
                or retention_days <= 0
            ):
                raise ValueError(
                    "Temporary and conversation memories "
                    "require a positive retention period."
                )

        return {
            "worth_remembering": True,
            "suggested_type": memory_type,
            "suggested_retention_days": retention_days,
            "memory_text": memory_text.strip(),
            "reason": reason.strip(),
            "latency_ms": round(
                elapsed_ms,
                2,
            ),
            "metadata": {
                "model": self.model_name,
            },
        }
