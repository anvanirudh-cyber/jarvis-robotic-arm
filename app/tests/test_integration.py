import unittest
from unittest.mock import Mock

from src.ai.ai_response import AIResponse
from src.brain import Brain
from src.conversation.conversation import Conversation
from src.tools.calculator_tool import CalculatorTool
from src.tools.time_tool import TimeTool
from src.tools.tool_registry import ToolRegistry
from src.tools.weather_tool import WeatherTool


class FakeAIEngine:

    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def generate(self, messages, tools):
        self.calls.append({
            "messages": messages,
            "tools": tools
        })

        if not self.responses:
            raise RuntimeError("No fake AI response available.")

        return self.responses.pop(0)


class TestJarvisIntegration(unittest.TestCase):

    def setUp(self):
        self.registry = ToolRegistry()

        self.registry.register(
            "calculator",
            CalculatorTool()
        )

        self.registry.register(
            "time",
            TimeTool()
        )

        self.registry.register(
            "weather",
            WeatherTool()
        )

        self.tool_router = Mock()
        self.tool_router.select.return_value = {
            "route": "none",
            "latency_ms": 0,
            "metadata": {},
        }

    def _brain(self, conversation):
        return Brain(
            conversation,
            self.registry,
            tool_router=self.tool_router,
        )

    def test_calculator_end_to_end(self):
        tool_call = Mock()
        tool_call.function.name = "calculator"
        tool_call.function.arguments = {
            "expression": "124 * 48"
        }

        ai = FakeAIEngine([
            AIResponse(
                text="",
                metadata={
                    "response_time_ms": 10
                },
                tool_calls=[tool_call]
            )
        ])

        conversation = Conversation(
            ai,
            self.registry
        )

        brain = self._brain(conversation)

        response = brain.think("124*48")

        self.assertEqual(
            response.text,
            "5952"
        )

    def test_division_by_zero_end_to_end(self):
        tool_call = Mock()
        tool_call.function.name = "calculator"
        tool_call.function.arguments = {
            "expression": "10 / 0"
        }

        ai = FakeAIEngine([
            AIResponse(
                text="",
                metadata={
                    "response_time_ms": 10
                },
                tool_calls=[tool_call]
            )
        ])

        conversation = Conversation(
            ai,
            self.registry
        )

        brain = self._brain(conversation)

        response = brain.think("10/0")

        self.assertEqual(
            response.text,
            "division by zero"
        )

    def test_time_end_to_end(self):
        tool_call = Mock()
        tool_call.function.name = "time"
        tool_call.function.arguments = {}

        ai = FakeAIEngine([
            AIResponse(
                text="",
                metadata={
                    "response_time_ms": 10
                },
                tool_calls=[tool_call]
            )
        ])

        conversation = Conversation(
            ai,
            self.registry
        )

        brain = self._brain(conversation)

        response = brain.think(
            "what time is it?"
        )

        self.assertRegex(
            response.text,
            r"^(1[0-2]|[1-9]):[0-5][0-9] (AM|PM)$"
        )

    def test_weather_end_to_end(self):
        weather = self.registry.get("weather")

        weather.execute = Mock(
            return_value={
                "location": "Issaquah",
                "state": "Washington",
                "temperature": 72,
                "condition": "Clear sky",
                "wind_speed": 5,
                "summary": "72°F, clear sky, 5 mph winds."
            }
        )

        tool_call = Mock()
        tool_call.function.name = "weather"
        tool_call.function.arguments = {
            "location": "Issaquah"
        }

        ai = FakeAIEngine([
            AIResponse(
                text="",
                metadata={
                    "response_time_ms": 10
                },
                tool_calls=[tool_call]
            )
        ])

        conversation = Conversation(
            ai,
            self.registry
        )

        brain = self._brain(conversation)

        response = brain.think(
            "weather in Issaquah"
        )

        self.assertEqual(
            response.text,
            "72°F, clear sky, 5 mph winds."
        )

        weather.execute.assert_called_once_with({
            "location": "Issaquah"
        })

    def test_multi_turn_calculator_context(self):
        tool_call = self._calculator_call("124 * 48")

        ai = FakeAIEngine([
            AIResponse(
                text="",
                metadata={
                    "response_time_ms": 10
                },
                tool_calls=[tool_call]
            )
        ])

        conversation = Conversation(
            ai,
            self.registry
        )

        brain = self._brain(conversation)

        response = brain.think("124*48")
        self.assertEqual(response.text, "5952")

        response = brain.think("+500")
        self.assertEqual(response.text, "6452")

        response = brain.think("*2")
        self.assertEqual(response.text, "12904")

        response = brain.think("/4")
        self.assertEqual(response.text, "3226")

        self.assertEqual(len(ai.calls), 1)

    @staticmethod
    def _calculator_call(expression):
        tool_call = Mock()
        tool_call.function.name = "calculator"
        tool_call.function.arguments = {
            "expression": expression
        }

        return tool_call


if __name__ == "__main__":
    unittest.main()
