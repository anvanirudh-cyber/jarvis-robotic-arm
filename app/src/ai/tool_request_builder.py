
import re

from src.ai.tool_router import ToolRouter


APP_TOOL_ROUTES = {
    "apple_mail_search",
    "apple_notes_search",
    "apple_messages_search",
    "whatsapp_database_search",
}


class ToolRequestBuilder:
    """
    Convert a router decision and natural-language request into
    deterministic tool arguments.

    The router decides WHETHER a tool is needed.

    This class decides WHAT arguments to send to that tool.

    No LLM call is performed here.
    """

    def build(
        self,
        route,
        message,
        previous_tool=None,
        arguments=None,
    ):
        if route in APP_TOOL_ROUTES:
            app_arguments = self._build_app_arguments(route, message)
            ToolRouter._validate_app_arguments(route, app_arguments)
            return {"tool": route, "arguments": app_arguments}

        if route in {"none", "deep"}:
            return None

        if route == "weather":
            return self._build_weather(
                message,
                previous_tool=previous_tool,
            )

        if route == "time":
            return self._build_time(message)

        if route == "calculator":
            return self._build_calculator(message)

        raise ValueError(
            f"Unsupported tool route: {route}"
        )

    def _build_app_arguments(self, route, message):
        text = message.strip().rstrip("?.!")
        lowered = text.lower()
        arguments = {}
        if route in {"apple_mail_search", "apple_notes_search"}:
            query = re.sub(r"\s+(?:in|on)\s+(?:apple\s+)?(?:mail|notes?)$", "", text, flags=re.I)
            query = re.sub(r"^(?:please\s+)?(?:find|search|look\s+for|look\s+up)\s+", "", query, flags=re.I)
            query = re.sub(r"^(?:my\s+)?(?:apple\s+)?(?:mail|notes?)\s+for\s+", "", query, flags=re.I)
            query = re.sub(r"^(?:the\s+)?(?:latest\s+)?", "", query, flags=re.I)
            query = re.sub(r"\s+from\s+.+$", "", query, flags=re.I)
            query = re.sub(r"^(?:my\s+)?(?:apple\s+)?(?:mail|notes?)\s+for\s+", "", query, flags=re.I)
            recipe = re.fullmatch(r"(?:my\s+)?(recipe|recipes)\s+for\s+(.+)", query, flags=re.I)
            if recipe:
                query = f"{recipe.group(2)} {recipe.group(1).lower()}"
            query = re.sub(r"\s+(?:email|emails|message|messages|note|notes)$", "", query, flags=re.I)
            if query:
                if query.lower() not in {"email", "emails", "note", "notes", "mail"}:
                    arguments["query"] = query
            if re.search(r"\b(latest|recent)\b", text, re.I):
                arguments["max_results"] = 3
            return arguments

        date_matches = re.findall(r"\b(\d{4}-\d{2}-\d{2})\b", text)
        if date_matches:
            arguments["start_date"] = date_matches[0]
            if len(date_matches) > 1:
                arguments["end_date"] = date_matches[1]
        if route in {"apple_messages_search", "whatsapp_database_search"}:
            contact = re.search(r"\b(?:from|with|by)\s+([A-Z][\w'-]*)\b|\b([A-Z][\w'-]*)'s\b", text)
            if contact:
                arguments["contact"] = contact.group(1) or contact.group(2)
            keyword = re.search(r"\b(?:about|mentioning|word|phrase|for)\s+(.+?)(?:\s+(?:after|before|between|from)\s+.*)?$", text, re.I)
            if keyword:
                value = keyword.group(1).strip().strip("'\"")
                value = re.sub(r"\s+from\s+\d{4}-\d{2}-\d{2}.*$", "", value)
                value = re.sub(r"^the\s+", "", value, flags=re.I)
                value = re.sub(r"^(?:word|phrase)\s+", "", value, flags=re.I)
                value = re.sub(r"^(?:[A-Z][\w'-]*'s)\s+", "", value) if route == "whatsapp_database_search" else value
                if route == "apple_messages_search" and "contact" in arguments:
                    value = re.sub(
                        rf"\s+(?:from|with|by)\s+{re.escape(arguments['contact'])}.*$",
                        "",
                        value,
                        flags=re.I,
                    )
                if value.lower() in {"a conversation", "conversation"}:
                    value = ""
                if route == "whatsapp_database_search" and value.lower() in {
                    "message", "messages", "chat", "chats", "history",
                }:
                    value = ""
                if value:
                    arguments["keyword"] = value
            if "keyword" not in arguments:
                possessive = re.search(r"\b[A-Z][\w'-]*'s\s+([\w -]+?)(?:\s+from\s+.*)?$", text)
                if possessive:
                    arguments["keyword"] = possessive.group(1).strip()
            return arguments
        return arguments

    # =============================================================
    # Weather
    # =============================================================

    def _build_weather(
        self,
        message,
        previous_tool=None,
    ):
        location = self._extract_location(message)

        arguments = {}

        if location:
            arguments["location"] = location

        relative_date = self._extract_relative_date(message)

        if relative_date:
            arguments["date"] = relative_date

        return {
            "tool": "weather",
            "arguments": arguments,
        }

    # =============================================================
    # Time
    # =============================================================

    def _build_time(self, message):
        location = self._extract_location(message)

        arguments = {}

        if location:
            arguments["location"] = location

        return {
            "tool": "time",
            "arguments": arguments,
        }

    # =============================================================
    # Calculator
    # =============================================================

    def _build_calculator(self, message):
        expression = self._extract_expression(message)

        if expression is None:
            return {
                "tool": "calculator",
                "arguments": {},
            }

        return {
            "tool": "calculator",
            "arguments": {
                "expression": expression,
            },
        }

    # =============================================================
    # Location extraction
    # =============================================================

    def _extract_location(self, message):
        text = message.strip()

        # Handle city-first requests such as:
        # "Issaquah weather"
        # "Seattle forecast tomorrow"
        #
        # Do not interpret phrases such as "what is the weather now"
        # as a location.
        match = re.match(
            r"^([A-Za-z][A-Za-z .,'-]*?)\s+"
            r"(?:weather|forecast)"
            r"(?:\s+(?:now|today|tonight|tomorrow))?"
            r"\s*[?!.,]*$",
            text,
            flags=re.IGNORECASE,
        )

        if match:
            candidate = match.group(1).strip()
            first_word = candidate.lower().split()[0]

            non_location_starters = {
                "what",
                "whats",
                "how",
                "is",
                "the",
                "current",
                "today",
                "tomorrow",
                "tonight",
                "weather",
                "forecast",
                "tell",
                "show",
                "give",
                "please",
            }

            if first_word not in non_location_starters:
                return candidate

        patterns = [
            r"\b(?:in|for|at|near)\s+"
            r"([A-Za-z][A-Za-z .,'-]*?)"
            r"(?:\?|$)",

            r"\b(?:weather|forecast)"
            r"\s+(?:in|for|at)\s+"
            r"([A-Za-z][A-Za-z .,'-]*?)"
            r"(?:\?|$)",

            r"\b(?:time)\s+(?:in|for|at)\s+"
            r"([A-Za-z][A-Za-z .,'-]*?)"
            r"(?:\?|$)",
        ]

        for pattern in patterns:
            match = re.search(
                pattern,
                text,
                flags=re.IGNORECASE,
            )

            if match:
                location = match.group(1).strip()

                location = re.sub(
                    r"[?!.,]+$",
                    "",
                    location,
                ).strip()

                # Remove common time phrases accidentally captured
                # after a location.
                location = re.sub(
                    r"\s+(?:now|today|tonight|tomorrow)$",
                    "",
                    location,
                    flags=re.IGNORECASE,
                ).strip()

                if location:
                    return location

        # Handle contextual location changes such as:
        # "What about Portland?"
        # "How about Seattle?"
        match = re.match(
            r"^(?:what|how)\s+about\s+"
            r"([A-Za-z][A-Za-z .,'-]*?)"
            r"\s*\??$",
            text,
            flags=re.IGNORECASE,
        )

        if match:
            candidate = match.group(1).strip()

            if candidate.lower() not in {
                "the weather",
                "weather",
                "the forecast",
                "forecast",
                "tomorrow",
                "there",
            }:
                return candidate

        return None

    # =============================================================
    # Relative date
    # =============================================================

    def _extract_relative_date(self, message):
        normalized = message.strip().lower()

        if re.search(r"\bday after tomorrow\b", normalized):
            return "day_after_tomorrow"

        if re.search(r"\btomorrow\b", normalized):
            return "tomorrow"

        if re.search(r"\btoday\b", normalized):
            return "today"

        if re.search(r"\btonight\b", normalized):
            return "today"

        return None

    # =============================================================
    # Calculator expression extraction
    # =============================================================

    def _extract_expression(self, message):
        normalized = message.strip().lower()

        # Remove conversational prefixes.
        normalized = re.sub(
            r"^(what is|calculate|compute|"
            r"please calculate|can you calculate)\s+",
            "",
            normalized,
        )

        normalized = normalized.rstrip("?! .").strip()

        # Convert common spoken operators.
        replacements = [
            (r"\bmultiplied\s+by\b", "*"),
            (r"\btimes\b", "*"),
            (r"\bdivided\s+by\b", "/"),
            (r"\bplus\b", "+"),
            (r"\bminus\b", "-"),
        ]

        for pattern, replacement in replacements:
            normalized = re.sub(
                pattern,
                replacement,
                normalized,
            )

        # Keep only a basic arithmetic expression.
        if not re.fullmatch(
            r"\s*[0-9+\-*/().\s]+\s*",
            normalized,
        ):
            return None

        expression = re.sub(
            r"\s+",
            " ",
            normalized,
        ).strip()

        return expression
