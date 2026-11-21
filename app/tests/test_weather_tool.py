import unittest
from unittest.mock import patch

from src.tools.weather_tool import WeatherTool


class TestWeatherTool(unittest.TestCase):

    def setUp(self):
        self.tool = WeatherTool()

    def test_missing_location(self):
        result = self.tool.execute({})

        self.assertEqual(
            result["error"],
            "Weather location must be a string."
        )

    def test_empty_location(self):
        result = self.tool.execute({
            "location": ""
        })

        self.assertEqual(
            result["error"],
            "Weather location cannot be empty."
        )

    @patch.object(
        WeatherTool,
        "_geocode"
    )
    @patch.object(
        WeatherTool,
        "_get_weather"
    )
    def test_current_weather(
        self,
        mock_get_weather,
        mock_geocode
    ):
        mock_geocode.return_value = {
            "name": "Issaquah",
            "admin1": "Washington",
            "latitude": 47.5301,
            "longitude": -122.03262
        }

        mock_get_weather.return_value = {
            "temperature": 72.4,
            "weather_code": 0,
            "wind_speed": 5.2
        }

        result = self.tool.execute({
            "location": "Issaquah"
        })

        self.assertEqual(
            result["location"],
            "Issaquah"
        )

        self.assertEqual(
            result["state"],
            "Washington"
        )

        self.assertEqual(
            result["temperature"],
            72
        )

        self.assertEqual(
            result["condition"],
            "Clear sky"
        )

        self.assertEqual(
            result["wind_speed"],
            5
        )

        self.assertEqual(
            result["summary"],
            "72°F, clear sky, 5 mph winds."
        )

    @patch.object(
        WeatherTool,
        "_geocode"
    )
    @patch.object(
        WeatherTool,
        "_get_daily_forecast"
    )
    def test_tomorrow_forecast(
        self,
        mock_get_forecast,
        mock_geocode
    ):
        mock_geocode.return_value = {
            "name": "Issaquah",
            "admin1": "Washington",
            "latitude": 47.5301,
            "longitude": -122.03262
        }

        mock_get_forecast.return_value = {
            "time": [
                "2026-08-22",
                "2026-08-23"
            ],
            "temperature_2m_max": [
                74.3,
                76.5
            ],
            "temperature_2m_min": [
                61.1,
                61.7
            ],
            "weather_code": [
                3,
                3
            ],
            "precipitation_probability_max": [
                12,
                12
            ]
        }

        result = self.tool.execute({
            "location": "Issaquah",
            "date": "tomorrow"
        })

        self.assertEqual(
            result["date"],
            "2026-08-23"
        )

        self.assertEqual(
            result["high"],
            76
        )

        self.assertEqual(
            result["low"],
            62
        )

        self.assertEqual(
            result["condition"],
            "Overcast"
        )

        self.assertEqual(
            result["precipitation_probability"],
            12
        )

        self.assertEqual(
            result["summary"],
            "76°F / 62°F, overcast, 12% chance of precipitation."
        )

    @patch.object(
        WeatherTool,
        "_search_location"
    )
    def test_location_not_found(
        self,
        mock_search
    ):
        mock_search.return_value = []

        result = self.tool.execute({
            "location": "NotARealPlace"
        })

        self.assertIn(
            "was not found",
            result["error"]
        )


if __name__ == "__main__":
    unittest.main()