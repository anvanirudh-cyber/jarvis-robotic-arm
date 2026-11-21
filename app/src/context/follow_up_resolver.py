import re


class FollowUpResolver:

    WEATHER_CONTEXT = "weather"

    def resolve(
        self,
        message,
        context_type,
    ):
        if not message:
            return {
                "is_follow_up": False,
            }

        if context_type != self.WEATHER_CONTEXT:
            return {
                "is_follow_up": False,
            }

        normalized = (
            message
            .strip()
            .lower()
        )

        if not normalized:
            return {
                "is_follow_up": False,
            }

        # Handle temperature-unit conversion as a deterministic weather
        # follow-up instead of sending it to the language model.
        temperature_unit = self._resolve_temperature_unit(normalized)
        if temperature_unit is not None:
            return {
                "is_follow_up": True,
                "intent": "weather_temperature_conversion",
                "unit": temperature_unit,
            }

        # Preserve the original response contract for
        # the simple "tomorrow" follow-up.
        if normalized in {
            "tomorrow",
            "tomorrow?",
        }:
            return {
                "is_follow_up": True,
                "intent": "weather_forecast",
                "relative_date": "tomorrow",
            }

        relative_date = self._resolve_relative_date(
            normalized
        )

        location = self._resolve_location(
            normalized
        )

        # Weather forecast follow-up.
        if relative_date is not None:
            return {
                "is_follow_up": True,
                "intent": "weather_forecast",
                "relative_date": relative_date,
                "location": location,
            }

        # "What about there?" / "How about there?"
        if self._is_contextual_location_reference(
            normalized
        ):
            return {
                "is_follow_up": True,
                "intent": "weather_current",
                "relative_date": None,
                "location": None,
            }

        # "What about Portland?" / "How about Portland?"
        if location is not None:
            if self._is_location_follow_up(
                normalized
            ):
                return {
                    "is_follow_up": True,
                    "intent": "weather_current",
                    "relative_date": None,
                    "location": location,
                }

        # Existing natural tomorrow phrases.
        if self._is_simple_tomorrow_follow_up(
            normalized
        ):
            return {
                "is_follow_up": True,
                "intent": "weather_forecast",
                "relative_date": "tomorrow",
                "location": None,
            }

        return {
            "is_follow_up": False,
        }

    # =============================================================
    # Temperature-unit resolution
    # =============================================================

    @staticmethod
    def _resolve_temperature_unit(message):
        """Return a unit only for a short, explicit conversion follow-up."""
        normalized = message.strip().lower().strip(" .?!")
        unit = r"(?:celsius|celcius|centigrade|fahrenheit|farenheit|°?c|°?f)"

        match = re.fullmatch(
            rf"(?:in|to|into)\s+({unit})",
            normalized,
        )
        if match is None:
            match = re.fullmatch(
                rf"convert(?:\s+(?:it|that|the temperature))?\s+to\s+({unit})",
                normalized,
            )
        if match is None:
            match = re.fullmatch(unit, normalized)

        if match is None:
            return None

        requested_unit = match.group(1) if match.lastindex else normalized
        if requested_unit in {"celsius", "celcius", "centigrade", "c", "°c"}:
            return "celsius"
        if requested_unit in {"fahrenheit", "farenheit", "f", "°f"}:
            return "fahrenheit"
        return None

    # =============================================================
    # Relative date resolution
    # =============================================================

    def _resolve_relative_date(
        self,
        message,
    ):
        if (
            "day after tomorrow" in message
        ):
            return "day_after_tomorrow"

        if "tomorrow" in message:
            return "tomorrow"

        if "next day" in message:
            return "tomorrow"

        return None

    # =============================================================
    # Location resolution
    # =============================================================

    def _resolve_location(
        self,
        message,
    ):
        prefixes = (
            "what about ",
            "how about ",
        )

        # ---------------------------------------------------------
        # "What about tomorrow in Portland?"
        # ---------------------------------------------------------

        location_marker = " in "

        if location_marker in message:
            before, after = message.split(
                location_marker,
                1,
            )

            after = (
                after
                .rstrip("?")
                .strip()
            )

            if after:
                return self._normalize_location(
                    after
                )

        # ---------------------------------------------------------
        # "What about Portland?"
        # ---------------------------------------------------------

        for prefix in prefixes:
            if not message.startswith(prefix):
                continue

            remainder = message[
                len(prefix):
            ].strip()

            remainder = (
                remainder
                .rstrip("?")
                .strip()
            )

            # Contextual reference.
            if remainder in {
                "there",
                "there tomorrow",
                "there the next day",
                "there next day",
            }:
                return None

            # Never interpret date phrases as locations.
            date_phrases = {
                "tomorrow",
                "next day",
                "the next day",
                "day after tomorrow",
                "the day after tomorrow",
            }

            if remainder in date_phrases:
                return None

            # Remove temporal suffixes.
            temporal_suffixes = (
                " tomorrow",
                " the next day",
                " next day",
                " the day after tomorrow",
                " day after tomorrow",
            )

            for suffix in temporal_suffixes:
                if remainder.endswith(
                    suffix
                ):
                    remainder = remainder[
                        :-len(suffix)
                    ].strip()
                    break

            if not remainder:
                return None

            if remainder in {
                "the weather",
                "weather",
                "the forecast",
                "forecast",
                "the temperature",
                "temperature",
            }:
                return None

            return self._normalize_location(
                remainder
            )

        return None

    def _normalize_location(
        self,
        location,
    ):
        if not location:
            return None

        words = location.split()

        return " ".join(
            word.capitalize()
            for word in words
        )

    # =============================================================
    # Pattern detection
    # =============================================================

    def _is_location_follow_up(
        self,
        message,
    ):
        return (
            message.startswith(
                "what about "
            )
            or message.startswith(
                "how about "
            )
        )

    def _is_contextual_location_reference(
        self,
        message,
    ):
        normalized = (
            message
            .rstrip("?")
            .strip()
        )

        return normalized in {
            "what about there",
            "how about there",
            "there",
            "and there",
        }

    def _is_simple_tomorrow_follow_up(
        self,
        message,
    ):
        normalized = (
            message
            .rstrip("?")
            .strip()
        )

        return normalized in {
            "what about tomorrow",
            "how about tomorrow",
            "and tomorrow",
            "next day",
            "the next day",
            "what about the next day",
            "how about the next day",
            "and the next day",
        }


if __name__ == "__main__":
    pass