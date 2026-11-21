import json
import logging

from ollama import Client

from src.config import OLLAMA_HOST, OLLAMA_ROUTER_MODEL


logger = logging.getLogger(__name__)


MEMORY_DECISION_MODEL = OLLAMA_ROUTER_MODEL

RETENTION_OPTIONS = (
    "none",
    "7_days",
    "30_days",
    "90_days",
    "1_year",
    "permanent",
)


MEMORY_DECISION_SYSTEM_PROMPT = """
You are the JARVIS memory decision assistant.

Your ONLY job is to determine whether the user's message contains
information that may be useful to remember later.

You do NOT save memory.
You do NOT delete memory.
You do NOT make the final decision.

You only provide a recommendation to JARVIS.

Return JSON only.

The JSON must contain exactly:

{
  "should_remember": true or false,
  "importance": "low" or "medium" or "high",
  "retention": "none" or "7_days" or "30_days" or "90_days"
                 or "1_year" or "permanent"
}

Rules:

- "should_remember": true when the message contains useful
  information about the user, their preferences, plans, decisions,
  important facts, or instructions that could improve future
  interactions.

- "should_remember": false for ordinary conversation, questions,
  greetings, jokes, temporary statements, or information that is
  unlikely to help JARVIS later.

- Use "low" for information that may occasionally be useful.

- Use "medium" for information that is reasonably useful across
  future conversations.

- Use "high" for information that is especially useful or likely
  to significantly improve future assistance.

Retention is only a recommendation.

Choose:

- "none" when should_remember is false.
- "7_days" for short-lived information.
- "30_days" for information useful for the near future.
- "90_days" for plans or preferences likely to matter for several months.
- "1_year" for information likely to remain useful for a long time.
- "permanent" only when the information appears to be a lasting
  preference or long-term instruction.

Important:

The user always makes the final decision about whether something
is remembered and how long it remains.

Examples:

User:
"I prefer aisle seats when I fly."

Return:
{"should_remember":true,"importance":"medium","retention":"1_year"}

User:
"I'm planning a trip next month."

Return:
{"should_remember":true,"importance":"medium","retention":"30_days"}

User:
"Remember that I prefer Indian restaurants."

Return:
{"should_remember":true,"importance":"high","retention":"permanent"}

User:
"What's the weather today?"

Return:
{"should_remember":false,"importance":"low","retention":"none"}

User:
"Thanks, that's helpful."

Return:
{"should_remember":false,"importance":"low","retention":"none"}
"""


class MemoryDecision:
    """
    Uses the small local AI model to recommend whether a message
    should become a memory and how long it should be retained.

    This class NEVER writes to MemoryStore.

    The user remains the final authority over memory creation
    and retention.
    """

    def __init__(
        self,
        model_name=MEMORY_DECISION_MODEL,
        host=None,
        client=None,
    ):
        self.model_name = model_name

        if client is not None:
            self.client = client
        else:
            configured_host = (
                host
                if host is not None
                else OLLAMA_HOST
            )

            self.client = Client(
                host=configured_host
            )

    def decide(self, message):
        """
        Return an AI recommendation.

        Example:

        {
            "should_remember": True,
            "importance": "medium",
            "retention": "1_year"
        }

        No memory is created by this method.
        """

        if not isinstance(message, str):
            raise ValueError(
                "Memory decision message must be a string."
            )

        message = message.strip()

        if not message:
            raise ValueError(
                "Memory decision message cannot be empty."
            )

        response = self.client.chat(
            model=self.model_name,
            messages=[
                {
                    "role": "system",
                    "content": MEMORY_DECISION_SYSTEM_PROMPT,
                },
                {
                    "role": "user",
                    "content": message,
                },
            ],
            format={
                "type": "object",
                "properties": {
                    "should_remember": {
                        "type": "boolean",
                    },
                    "importance": {
                        "type": "string",
                        "enum": [
                            "low",
                            "medium",
                            "high",
                        ],
                    },
                    "retention": {
                        "type": "string",
                        "enum": list(
                            RETENTION_OPTIONS
                        ),
                    },
                },
                "required": [
                    "should_remember",
                    "importance",
                    "retention",
                ],
                "additionalProperties": False,
            },
            think=False,
        )

        content = ""

        if response and response.message:
            content = response.message.content

        try:
            result = json.loads(content)

        except json.JSONDecodeError as exc:
            logger.warning(
                "Memory decision returned invalid JSON: %r",
                content,
            )

            raise ValueError(
                "Memory decision returned invalid JSON."
            ) from exc

        self._validate_result(result)

        return result

    def _validate_result(self, result):
        if not isinstance(result, dict):
            raise ValueError(
                "Memory decision must be a JSON object."
            )

        should_remember = result.get(
            "should_remember"
        )

        importance = result.get(
            "importance"
        )

        retention = result.get(
            "retention"
        )

        if not isinstance(
            should_remember,
            bool,
        ):
            raise ValueError(
                "should_remember must be boolean."
            )

        if importance not in {
            "low",
            "medium",
            "high",
        }:
            raise ValueError(
                "Invalid memory importance."
            )

        if retention not in RETENTION_OPTIONS:
            raise ValueError(
                "Invalid memory retention."
            )

        if (
            not should_remember
            and retention != "none"
        ):
            raise ValueError(
                "Non-memory decisions must use "
                "retention='none'."
            )

        if (
            should_remember
            and retention == "none"
        ):
            raise ValueError(
                "Memory decisions must specify "
                "a retention period."
            )