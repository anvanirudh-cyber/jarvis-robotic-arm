import json
import logging
import re
import time
from datetime import date

from src.ai.mlx_adapter import MLXAdapter
from src.config import MLX_ROUTER_HOST, MLX_ROUTER_MODEL


logger = logging.getLogger(__name__)


DEFAULT_ROUTER_MODEL = MLX_ROUTER_MODEL

ROUTES = (
    "none",
    "weather",
    "time",
    "calculator",
    "deep",
    "apple_mail_search",
    "apple_notes_search",
    "apple_messages_search",
    "whatsapp_database_search",
)

APP_TOOL_ARGUMENTS = {
    "apple_mail_search": {"query", "max_results"},
    "apple_notes_search": {"query", "max_results"},
    "apple_messages_search": {"contact", "keyword", "start_date", "end_date", "max_results"},
    "whatsapp_database_search": {"contact", "keyword", "start_date", "end_date", "max_results"},
}


ROUTER_SYSTEM_PROMPT = """
You are the JARVIS tool router.

Your ONLY job is to classify the user's request into exactly ONE
of these routes:

none
weather
time
calculator
deep
apple_mail_search
apple_notes_search
apple_messages_search
whatsapp_database_search

Call select_route once. Do not return arguments.

Route meanings:
- none: normal conversation, simple facts, and simple explanations.
- weather: weather, conditions, or forecasts.
- time: current local time in a place.
- calculator: requested arithmetic or calculation.
- deep: detailed explanations, analysis, coding, debugging, and architecture
  when app-specific search is not required.
- apple_mail_search: search or read email in Apple Mail.
- apple_notes_search: search or read notes in Apple Notes.
- apple_messages_search: search Apple Messages/texts, preserving contact,
  keyword, and date filters.
- whatsapp_database_search: search WhatsApp chats, preserving contact,
  keyword, and date filters.

Email search or read requests use apple_mail_search. Apple Notes search or
read requests use apple_notes_search. Text or message searches use
apple_messages_search by default. Any explicit WhatsApp mention, WhatsApp
contact, or WhatsApp chat uses whatsapp_database_search, even if the wording
is unclear or non-English-sounding. App-specific search takes precedence over
deep. Preserve contact, keyword, and date filters; never invent filters.
JARVIS integrations are read-only: never route a request to write or modify
data. The word "message" alone does not select Apple Messages.

Rules:

- Use "weather" only when the user is asking about weather,
  forecast, temperature, conditions, wind, rain, snow, etc.

- Use "time" only when the user is asking what time it is.

- Use "calculator" only when the user explicitly asks to perform
  arithmetic or a mathematical calculation.

- Use "none" for normal conversation, simple facts, and simple explanations.

- Use "deep" for detailed explanations, analysis, coding, debugging, and
  architecture when app-specific search is not required.

- A location by itself does NOT mean weather.

- A number by itself does NOT mean calculator.

- Words such as "capital", "API", "city", "country", "Seattle",
  or "Tennessee" do not determine the route.

- Follow-up requests should use the conversation context.

- If you are uncertain whether a tool is required, choose "none".

- Use "none" for normal casual chat, simple explanations, and simple facts.

Examples:

"What is the capital of Tennessee?"
-> select_route(route="none")

"Explain what an API is."
-> select_route(route="none")

"What's the weather in Seattle?"
-> select_route(route="weather")

"What about tomorrow?"
with previous weather conversation
-> select_route(route="weather")

"What time is it in Seattle?"
-> select_route(route="time")

"124 times 36"
-> select_route(route="calculator")

"Review this architecture and explain its tradeoffs."
-> select_route(route="deep")

"Compare these database migration strategies and explain the tradeoffs."
-> select_route(route="deep")

"Find the flight confirmation in Apple Mail."
-> select_route(route="apple_mail_search")

"Find my packing list in Apple Notes."
-> select_route(route="apple_notes_search")

"Find Messages from Maya about the launch."
-> select_route(route="apple_messages_search")

"Find texts from Priya between 2025-03-01 and 2025-03-08."
-> select_route(route="apple_messages_search")

"Search WhatsApp history for Casey's receipt."
-> select_route(route="whatsapp_database_search")

Use the select_route function for the result.
"""

TEXT_ROUTE_SYSTEM_PROMPT = ROUTER_SYSTEM_PROMPT.replace(
    "Call select_route once. Do not return arguments.",
    "Return exactly one route label from the list above. Return no other text or arguments.",
).replace("Use the select_route function for the result.", "Return only the route label.")
TEXT_ROUTE_SYSTEM_PROMPT = TEXT_ROUTE_SYSTEM_PROMPT.replace(
    "Return exactly one route label from the list above. Return no other text or arguments.",
    "Return exactly one route label from the list above. Return no other text or arguments.\n\n"
    "Priority rule: App-specific mentions (Mail, Notes, Apple Messages, WhatsApp) "
    "always select their matching search route. Weather applies only to actual "
    "weather questions.\n\n"
    'Contrast: "Find tomorrow\'s forecast email in Apple Mail." -> apple_mail_search',
)
TEXT_ROUTE_SYSTEM_PROMPT = re.sub(
    r'-> select_route\(route="([^\"]+)"\)',
    r"-> \1",
    TEXT_ROUTE_SYSTEM_PROMPT,
)


class ToolRouter:

    @staticmethod
    def _deterministic_route(message, conversation=None, previous_tool=None):
        text = str(message).lower()
        # Keep write requests on the existing model path; integrations are read-only.
        if re.match(
            r"^\s*(?:(?:please|can you|could you|would you)\s+)*(?:send|write|compose|reply|forward|delete|edit|create|modify|update)\b",
            text,
        ):
            return None

        whatsapp_context = previous_tool == "whatsapp_database_search"
        if conversation:
            try:
                context_text = json.dumps(conversation, ensure_ascii=False, default=str).lower()
            except (TypeError, ValueError):
                context_text = str(conversation).lower()
            refers_to_chat = re.search(
                r"\b(?:chat|message|messages|text|texts|contact|that|those|them|it|same|previous|last|recent)\b",
                text,
            )
            whatsapp_context = whatsapp_context or (
                "whatsapp" in context_text and bool(refers_to_chat)
            )

        if re.search(r"\bwhats\s*app\b", text) or whatsapp_context:
            return "whatsapp_database_search"
        if re.search(r"\b(?:apple\s+)?mail\b|\be\s*-?mail\b", text):
            return "apple_mail_search"
        if re.search(r"\b(?:apple\s+)?notes?\b", text):
            return "apple_notes_search"
        if re.search(r"\b(?:messages?|texts)\b", text):
            return "apple_messages_search"
        if re.search(
            r"\b(?:deep|detailed|analysis|analyze|analyse|coding|code|debug|debugging|architecture|architectural)\b"
            r"|\bexplain\s+(?:this|the|in detail|thoroughly)\b"
            r"|(?=.*\bcompare\b)(?=.*\b(?:database|migration|architecture|codebase|system|technical)\b)"
            r"(?=.*\bstrateg(?:y|ies)\b)"
            r"|\bplan\b.{0,60}\b(?:staged|phased)\b.{0,40}\brefactor\b",
            text,
        ):
            return "deep"
        return None

    def __init__(
        self,
        model_name=DEFAULT_ROUTER_MODEL,
        adapter=None,
        route_mode="text",
    ):
        if route_mode != "text":
            raise ValueError("route_mode must be 'text'.")
        self.model_name = model_name
        self.adapter = adapter or MLXAdapter(model_name, MLX_ROUTER_HOST, num_ctx=2048, max_tokens=80)
        self.route_mode = route_mode

    def select(
        self,
        message,
        conversation=None,
        previous_tool=None,
    ):
        """
        Classify a user request into one of the supported routes.

        conversation:
            Optional prior conversation context. Kept for compatibility
            with the existing ToolRouter contract and tests.

        previous_tool:
            Optional lightweight signal identifying the most recently
            used tool. This avoids sending the entire conversation when
            Brain already knows the previous tool.
        """

        start = time.perf_counter()

        route = self._deterministic_route(message, conversation, previous_tool)
        if route is not None:
            elapsed_ms = (time.perf_counter() - start) * 1000
            logger.info("Tool route selected: route=%s validation=passed source=deterministic", route)
            return {
                "route": route,
                "arguments": {},
                "latency_ms": round(elapsed_ms, 2),
                "metadata": {
                    "model": self.model_name,
                    "route_mode": self.route_mode,
                    "response_tokens": None,
                    "prompt_tokens": None,
                },
            }

        messages = [
            {
                "role": "system",
                "content": TEXT_ROUTE_SYSTEM_PROMPT,
            }
        ]

        # ---------------------------------------------------------
        # Existing conversation context
        # ---------------------------------------------------------
        #
        # Keep this because the existing tests and callers already
        # use ToolRouter.select(..., conversation=...).
        #
        if conversation:
            messages.append(
                {
                    "role": "user",
                    "content": (
                        "CONVERSATION CONTEXT:\n"
                        + json.dumps(
                            conversation,
                            separators=(",", ":"),
                        )
                    ),
                }
            )

        # ---------------------------------------------------------
        # Lightweight previous-tool signal
        # ---------------------------------------------------------
        #
        # This is the new optimization.
        #
        # Brain can provide something like:
        #
        #     previous_tool="weather"
        #
        # without having to reconstruct the entire conversation.
        #
        if previous_tool:
            messages.append(
                {
                    "role": "user",
                    "content": (
                        "PREVIOUS TOOL:\n"
                        f"{previous_tool}"
                    ),
                }
            )

        # ---------------------------------------------------------
        # Current request
        # ---------------------------------------------------------

        messages.append(
            {
                "role": "user",
                "content": (
                    "CURRENT USER REQUEST:\n"
                    + message
                ),
            }
        )

        try:
            response = self.adapter.generate(messages, max_tokens=16)
        except Exception as exc:
            logger.warning("Tool route generation failed: attempt=%s error_type=%s", 1, type(exc).__name__)
            raise
        route = response.text
        if route not in ROUTES:
            reason = "unknown_route" if isinstance(route, str) and route.isidentifier() else "malformed_response"
            logger.warning("Tool route validation failed: outcome=rejected reason=%s", reason)
            raise ValueError("Router returned invalid route.")
        elapsed_ms = (time.perf_counter() - start) * 1000
        logger.info("Tool route selected: route=%s validation=passed", route)

        return {
            "route": route,
            "arguments": {},
            "latency_ms": round(
                elapsed_ms,
                2,
            ),
            "metadata": {
                "model": self.model_name,
                "route_mode": self.route_mode,
                "response_tokens": getattr(
                    response,
                    "eval_count",
                    None,
                ),
                "prompt_tokens": getattr(
                    response,
                    "prompt_eval_count",
                    None,
                ),
            },
        }

    @staticmethod
    def _validation_rejection_reason(arguments, error):
        message = str(error)
        if message.startswith("Unsupported arguments") or " requires " in message or "together, or neither" in message:
            return "malformed_arguments"
        if "max_results must be" in message:
            value = arguments.get("max_results")
            if isinstance(value, bool) or not isinstance(value, int):
                return "invalid_field_type"
            return "invalid_field_value"
        if "must use YYYY-MM-DD format" in message:
            field = "start_date" if "start_date" in message else "end_date"
            return "invalid_field_type" if not isinstance(arguments.get(field), str) else "invalid_field_value"
        if "must be non-empty text" in message:
            return (
                "invalid_field_type"
                if any(not isinstance(value, str) for value in arguments.values())
                else "invalid_field_value"
            )
        return "invalid_field_value"

    @staticmethod
    def _validate_app_arguments(route, arguments):
        allowed = APP_TOOL_ARGUMENTS[route]
        if set(arguments) - allowed:
            raise ValueError(f"Unsupported arguments for route {route!r}.")
        for key, value in arguments.items():
            if key == "max_results":
                if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 10:
                    raise ValueError("max_results must be an integer from 1 to 10.")
            elif key in {"start_date", "end_date"}:
                try:
                    if not isinstance(value, str) or date.fromisoformat(value).isoformat() != value:
                        raise ValueError
                except ValueError as exc:
                    raise ValueError(f"{key} must use YYYY-MM-DD format.") from exc
            elif not isinstance(value, str) or not value.strip():
                raise ValueError(f"{key} must be non-empty text.")

        start_date = arguments.get("start_date")
        end_date = arguments.get("end_date")
        if start_date and end_date and start_date > end_date:
            raise ValueError("start_date must be on or before end_date.")

        if route in {"apple_mail_search", "apple_notes_search"} and not arguments.get("query"):
            raise ValueError(f"{route} requires query.")
        if route == "apple_messages_search" and not any(
            arguments.get(key) for key in ("contact", "keyword", "start_date", "end_date")
        ):
            raise ValueError("apple_messages_search requires a search filter.")
        if route == "whatsapp_database_search" and not any(
            arguments.get(key) for key in ("contact", "keyword", "start_date", "end_date")
        ):
            raise ValueError("whatsapp_database_search requires a search filter.")
