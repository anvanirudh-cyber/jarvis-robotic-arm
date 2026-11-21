from src.ai.ai_response import AIResponse
from src.context.follow_up_resolver import FollowUpResolver


class WeatherCapability:

    context_type = "weather"
    tool_name = "weather"

    def __init__(self, follow_up_resolver=None):
        self.follow_up_resolver = (
            follow_up_resolver
            if follow_up_resolver is not None
            else FollowUpResolver()
        )

    def handles_tool(self, tool_name):
        return tool_name == self.tool_name

    def handle_message(self, message, context, tool_executor):
        if not context.has(self.context_type):
            return None

        resolution = self.follow_up_resolver.resolve(
            message,
            self.context_type,
        )

        if not resolution.get("is_follow_up"):
            return None

        context_data = context.get_data(self.context_type) or {}

        # A unit-conversion follow-up should use the temperature from the
        # previous weather result, without another network request or LLM call.
        if resolution.get("intent") == "weather_temperature_conversion":
            temperature = context_data.get("temperature")
            location = context_data.get("location")
            unit = resolution.get("unit")

            if not isinstance(temperature, (int, float)) or not location:
                return None

            context.consume(self.context_type)

            if unit == "celsius":
                converted = (float(temperature) - 32) * 5 / 9
                temperature_text = f"{converted:.1f}°C"
            elif unit == "fahrenheit":
                temperature_text = f"{float(temperature):.0f}°F"
            else:
                return None

            return AIResponse(
                text=f"{temperature_text} in {location}.",
                metadata={"response_time_ms": 0},
            )

        previous_location = context_data.get("location")
        location = resolution.get("location") or previous_location

        if not location:
            return None

        arguments = {"location": location}
        if (
            resolution.get("intent") == "weather_forecast"
            and resolution.get("relative_date")
        ):
            arguments["date"] = resolution["relative_date"]

        context.consume(self.context_type)
        result = tool_executor.execute_request(self.tool_name, arguments)

        if "error" in result:
            return AIResponse(
                text=str(result["error"]),
                metadata={"response_time_ms": 0},
            )

        return AIResponse(
            text=self.format_result(result),
            metadata={"response_time_ms": 0},
        )

    def handle_tool_result(self, arguments, result, context):
        location = result.get("location") or arguments.get("location")

        if location:
            context_data = {"location": location}

            # Keep the returned temperature so a follow-up such as
            # "in Celsius" can be answered locally and deterministically.
            if isinstance(result.get("temperature"), (int, float)):
                context_data["temperature"] = result["temperature"]

            context.clear()
            context.set(
                self.context_type,
                context_data,
                turns=1,
            )

    @staticmethod
    def format_result(result):
        if result.get("date"):
            return (
                f"{result['high']}°F / {result['low']}°F, "
                f"{result['condition'].lower()}, "
                f"{result['precipitation_probability']}% "
                "chance of precipitation."
            )

        if "summary" in result:
            return result["summary"]

        return (
            f"{result['temperature']}°F, "
            f"{result['condition'].lower()}, "
            f"{result['wind_speed']} mph winds."
        )
