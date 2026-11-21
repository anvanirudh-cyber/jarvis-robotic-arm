import unittest

from src.context.follow_up_resolver import FollowUpResolver


class TestFollowUpResolver(unittest.TestCase):

    def setUp(self):
        self.resolver = FollowUpResolver()

    def test_tomorrow(self):
        result = self.resolver.resolve(
            "tomorrow",
            "weather",
        )

        self.assertEqual(
            result,
            {
                "is_follow_up": True,
                "intent": "weather_forecast",
                "relative_date": "tomorrow",
            },
        )

    def test_tomorrow_question(self):
        result = self.resolver.resolve(
            "tomorrow?",
            "weather",
        )

        self.assertTrue(
            result["is_follow_up"]
        )

    def test_what_about_tomorrow(self):
        result = self.resolver.resolve(
            "What about tomorrow?",
            "weather",
        )

        self.assertTrue(
            result["is_follow_up"]
        )

    def test_how_about_tomorrow(self):
        result = self.resolver.resolve(
            "How about tomorrow?",
            "weather",
        )

        self.assertTrue(
            result["is_follow_up"]
        )

    def test_and_tomorrow(self):
        result = self.resolver.resolve(
            "And tomorrow?",
            "weather",
        )

        self.assertTrue(
            result["is_follow_up"]
        )

    def test_weather_tomorrow(self):
        result = self.resolver.resolve(
            "What's the weather tomorrow?",
            "weather",
        )

        self.assertTrue(
            result["is_follow_up"]
        )

    def test_forecast_tomorrow(self):
        result = self.resolver.resolve(
            "What's the forecast tomorrow?",
            "weather",
        )

        self.assertTrue(
            result["is_follow_up"]
        )

    def test_temperature_tomorrow(self):
        result = self.resolver.resolve(
            "What will the temperature be tomorrow?",
            "weather",
        )

        self.assertTrue(
            result["is_follow_up"]
        )

    def test_rain_tomorrow(self):
        result = self.resolver.resolve(
            "Will it rain tomorrow?",
            "weather",
        )

        self.assertTrue(
            result["is_follow_up"]
        )

    def test_next_day(self):
        result = self.resolver.resolve(
            "What about the next day?",
            "weather",
        )

        self.assertTrue(
            result["is_follow_up"]
        )

    def test_unrelated_question(self):
        result = self.resolver.resolve(
            "What is the capital of Tennessee?",
            "weather",
        )

        self.assertFalse(
            result["is_follow_up"]
        )

    def test_weather_context_required(self):
        result = self.resolver.resolve(
            "What about tomorrow?",
            "calculator",
        )

        self.assertFalse(
            result["is_follow_up"]
        )

    def test_empty_message(self):
        result = self.resolver.resolve(
            "",
            "weather",
        )

        self.assertFalse(
            result["is_follow_up"]
        )

    def test_none_message(self):
        result = self.resolver.resolve(
            None,
            "weather",
        )

        self.assertFalse(
            result["is_follow_up"]
        )

    def test_what_about_portland(self):
        result = self.resolver.resolve(
            "What about Portland?",
            "weather",
        )

        self.assertEqual(
            result,
            {
                "is_follow_up": True,
                "intent": "weather_current",
                "relative_date": None,
                "location": "Portland",
            },
        )

    def test_how_about_portland(self):
        result = self.resolver.resolve(
            "How about Portland?",
            "weather",
        )

        self.assertEqual(
            result,
            {
                "is_follow_up": True,
                "intent": "weather_current",
                "relative_date": None,
                "location": "Portland",
            },
        )

    def test_what_about_there(self):
        result = self.resolver.resolve(
            "What about there?",
            "weather",
        )

        self.assertEqual(
            result,
            {
                "is_follow_up": True,
                "intent": "weather_current",
                "relative_date": None,
                "location": None,
            },
        )

    def test_how_about_there_tomorrow(self):
        result = self.resolver.resolve(
            "How about there tomorrow?",
            "weather",
        )

        self.assertEqual(
            result,
            {
                "is_follow_up": True,
                "intent": "weather_forecast",
                "relative_date": "tomorrow",
                "location": None,
            },
        )

    def test_day_after_tomorrow(self):
        result = self.resolver.resolve(
            "What about the day after tomorrow?",
            "weather",
        )

        self.assertEqual(
            result,
            {
                "is_follow_up": True,
                "intent": "weather_forecast",
                "relative_date": "day_after_tomorrow",
                "location": None,
            },
        )

    def test_tomorrow_in_portland(self):
        result = self.resolver.resolve(
            "What about tomorrow in Portland?",
            "weather",
        )

        self.assertEqual(
            result,
            {
                "is_follow_up": True,
                "intent": "weather_forecast",
                "relative_date": "tomorrow",
                "location": "Portland",
            },
        )

    def test_capital_of_tennessee_is_not_weather_follow_up(
        self,
    ):
        result = self.resolver.resolve(
            "What is the capital of Tennessee?",
            "weather",
        )

        self.assertFalse(
            result["is_follow_up"]
        )

    def test_general_portland_question_is_not_weather_follow_up(
        self,
    ):
        result = self.resolver.resolve(
            "Tell me about Portland.",
            "weather",
        )

        self.assertFalse(
            result["is_follow_up"]
        )

    def test_calculation_is_not_weather_follow_up(
        self,
    ):
        result = self.resolver.resolve(
            "What is 124 times 36?",
            "weather",
        )

        self.assertFalse(
            result["is_follow_up"]
        )

if __name__ == "__main__":
    unittest.main()