import time

import requests

from ..config import HTTP_TIMEOUT


class WeatherTool:

    GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
    WEATHER_URL = "https://api.open-meteo.com/v1/forecast"

    def _get_json(self, url, params):
        last_error = None
        for attempt in range(2):
            try:
                response = requests.get(
                    url,
                    params=params,
                    timeout=max(HTTP_TIMEOUT, 12),
                )
                response.raise_for_status()
                return response.json()
            except requests.RequestException as exc:
                last_error = exc
                if attempt == 0:
                    time.sleep(0.25)
        raise last_error

    def definition(self):
        return {
            "type": "function",
            "function": {
                "name": "weather",
                "description": (
                    "Get current weather or a daily weather forecast "
                    "for a location. Use this tool for weather questions, "
                    "including follow-up questions such as 'tomorrow' "
                    "when the previous conversation established a location."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "location": {
                            "type": "string",
                            "description": "City, state, or country."
                        },
                        "date": {
                            "type": "string",
                            "description": (
                                "Optional forecast date. Use 'today', "
                                "'tomorrow', or YYYY-MM-DD. "
                                "Omit for current weather."
                            )
                        }
                    },
                    "required": ["location"]
                }
            }
        }

    def execute(self, arguments):
        if not isinstance(arguments, dict):
            return {
                "error": "Weather arguments must be an object."
            }

        location = arguments.get("location")

        if not isinstance(location, str):
            return {
                "error": "Weather location must be a string."
            }

        location = location.strip()

        if not location:
            return {
                "error": "Weather location cannot be empty."
            }

        date = arguments.get("date")

        if date is not None:
            if not isinstance(date, str):
                return {
                    "error": "Weather date must be a string."
                }

            date = date.strip().lower()

            if not date:
                return {
                    "error": "Weather date cannot be empty."
                }

        try:
            place = self._geocode(location)

            if place is None:
                return {
                    "error": f"Location '{location}' was not found."
                }

            if date:
                return self._get_forecast(place, date)

            return self._get_current_weather(place)

        except requests.RequestException:
            return {
                "error": "Weather service is currently unavailable."
            }

        except (KeyError, TypeError, ValueError):
            return {
                "error": "Weather data could not be processed."
            }

    def _get_current_weather(self, place):
        weather = self._get_weather(
            place["latitude"],
            place["longitude"]
        )

        temperature = round(weather["temperature"])
        wind_speed = round(weather["wind_speed"])
        condition = self._weather_condition(
            weather["weather_code"]
        )

        return {
            "location": place["name"],
            "state": place["admin1"],
            "temperature": temperature,
            "condition": condition,
            "wind_speed": wind_speed,
            "summary": (
                f"{temperature}°F, "
                f"{condition.lower()}, "
                f"{wind_speed} mph winds."
            )
        }

    def _get_forecast(self, place, date):
        forecast = self._get_daily_forecast(
            place["latitude"],
            place["longitude"]
        )

        dates = forecast["time"]

        if date == "today":
            target_date = dates[0]

        elif date == "tomorrow":
            if len(dates) < 2:
                return {
                    "error": "Tomorrow's forecast is unavailable."
                }

            target_date = dates[1]

        else:
            target_date = date

        if target_date not in dates:
            return {
                "error": f"No forecast available for {date}."
            }

        index = dates.index(target_date)

        high = round(
            forecast["temperature_2m_max"][index]
        )

        low = round(
            forecast["temperature_2m_min"][index]
        )

        condition = self._weather_condition(
            forecast["weather_code"][index]
        )

        precipitation = forecast[
            "precipitation_probability_max"
        ][index]

        return {
            "location": place["name"],
            "state": place["admin1"],
            "date": target_date,
            "high": high,
            "low": low,
            "condition": condition,
            "precipitation_probability": precipitation,
            "summary": (
                f"{high}°F / {low}°F, "
                f"{condition.lower()}, "
                f"{precipitation}% chance of precipitation."
            )
        }

    def _geocode(self, location):
        results = self._search_location(location)

        if not results:
            city = location.split(",")[0].strip()
            results = self._search_location(city)

        if not results:
            return None

        for result in results:
            if result.get("feature_code") == "PPL":
                return result

        return results[0]

    def _search_location(self, location):
        data = self._get_json(
            self.GEOCODING_URL,
            {
                "name": location,
                "count": 5,
                "language": "en",
                "format": "json"
            },
        )
        return data.get("results", [])

    def _get_weather(self, latitude, longitude):
        data = self._get_json(
            self.WEATHER_URL,
            {
                "latitude": latitude,
                "longitude": longitude,
                "current": (
                    "temperature_2m,"
                    "weather_code,"
                    "wind_speed_10m"
                ),
                "temperature_unit": "fahrenheit",
                "wind_speed_unit": "mph"
            },
        )

        return {
            "temperature": data["current"]["temperature_2m"],
            "weather_code": data["current"]["weather_code"],
            "wind_speed": data["current"]["wind_speed_10m"]
        }

    def _get_daily_forecast(self, latitude, longitude):
        data = self._get_json(
            self.WEATHER_URL,
            {
                "latitude": latitude,
                "longitude": longitude,
                "daily": (
                    "temperature_2m_max,"
                    "temperature_2m_min,"
                    "weather_code,"
                    "precipitation_probability_max"
                ),
                "temperature_unit": "fahrenheit",
                "forecast_days": 8,
                "timezone": "auto"
            },
        )

        return data["daily"]

    def _weather_condition(self, code):
        conditions = {
            0: "Clear sky",
            1: "Mainly clear",
            2: "Partly cloudy",
            3: "Overcast",
            45: "Foggy",
            48: "Foggy",
            51: "Light drizzle",
            53: "Drizzle",
            55: "Heavy drizzle",
            61: "Light rain",
            63: "Rain",
            65: "Heavy rain",
            71: "Light snow",
            73: "Snow",
            75: "Heavy snow",
            80: "Light rain showers",
            81: "Rain showers",
            82: "Heavy rain showers",
            95: "Thunderstorm",
            96: "Thunderstorm with hail",
            99: "Thunderstorm with heavy hail"
        }

        return conditions.get(code, "Unknown")