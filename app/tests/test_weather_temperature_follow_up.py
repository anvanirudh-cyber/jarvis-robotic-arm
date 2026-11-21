import unittest
from unittest.mock import Mock

from src.context.follow_up_resolver import FollowUpResolver
from src.capabilities.weather_capability import WeatherCapability


class TestWeatherTemperatureFollowUp(unittest.TestCase):
    def setUp(self):
        self.resolver = FollowUpResolver()

    def test_celsius_follow_up_with_common_misspelling(self):
        result = self.resolver.resolve("in celcius", "weather")

        self.assertEqual(
            result,
            {
                "is_follow_up": True,
                "intent": "weather_temperature_conversion",
                "unit": "celsius",
            },
        )

    def test_celsius_follow_up_with_correct_spelling(self):
        result = self.resolver.resolve("convert to Celsius", "weather")

        self.assertEqual(result["unit"], "celsius")

    def test_fahrenheit_follow_up(self):
        result = self.resolver.resolve("in Fahrenheit", "weather")

        self.assertEqual(result["unit"], "fahrenheit")

    def test_conversion_uses_previous_weather_result_without_calling_tool(self):
        capability = WeatherCapability(self.resolver)
        context = Mock()
        context.has.return_value = True
        context.get_data.return_value = {
            "location": "Issaquah",
            "temperature": 43,
        }
        executor = Mock()

        response = capability.handle_message("in celcius", context, executor)

        self.assertEqual(response.text, "6.1°C in Issaquah.")
        context.consume.assert_called_once_with("weather")
        executor.execute_request.assert_not_called()

    def test_conversion_without_saved_temperature_falls_through(self):
        capability = WeatherCapability(self.resolver)
        context = Mock()
        context.has.return_value = True
        context.get_data.return_value = {"location": "Issaquah"}
        executor = Mock()

        response = capability.handle_message("in Celsius", context, executor)

        self.assertIsNone(response)
        executor.execute_request.assert_not_called()


if __name__ == "__main__":
    unittest.main()
