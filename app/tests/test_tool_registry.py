import unittest

from src.tools.calculator_tool import CalculatorTool
from src.tools.time_tool import TimeTool
from src.tools.tool_registry import ToolRegistry
from src.tools.weather_tool import WeatherTool


class TestToolRegistry(unittest.TestCase):

    def setUp(self):
        self.registry = ToolRegistry()

    def test_register_and_get(self):
        calculator = CalculatorTool()

        self.registry.register(
            "calculator",
            calculator
        )

        self.assertIs(
            self.registry.get("calculator"),
            calculator
        )

    def test_unknown_tool_returns_none(self):
        self.assertIsNone(
            self.registry.get("does_not_exist")
        )

    def test_definitions(self):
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

        definitions = self.registry.definitions()

        self.assertEqual(
            len(definitions),
            3
        )

        names = {
            definition["function"]["name"]
            for definition in definitions
        }

        self.assertEqual(
            names,
            {
                "calculator",
                "time",
                "weather"
            }
        )


if __name__ == "__main__":
    unittest.main()