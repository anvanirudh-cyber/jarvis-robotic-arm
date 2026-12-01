
import re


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
    ):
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
