import unittest
from datetime import datetime
from unittest.mock import patch

from src.tools.time_tool import TimeTool


class TestTimeTool(unittest.TestCase):

    def setUp(self):
        self.tool = TimeTool()

    def test_returns_time(self):
        result = self.tool.execute({})

        self.assertIn("time", result)
        self.assertIn("summary", result)
        self.assertEqual(
            result["summary"],
            result["time"]
        )

    def test_returns_timezone(self):
        result = self.tool.execute({})

        self.assertEqual(
            result["timezone"],
            "America/Los_Angeles"
        )

    def test_time_format(self):
        result = self.tool.execute({})

        parsed = datetime.strptime(
            result["time"],
            "%I:%M %p"
        )

        self.assertIsNotNone(parsed)

    def test_invalid_arguments(self):
        result = self.tool.execute([])

        self.assertEqual(
            result["error"],
            "Time arguments must be an object."
        )


if __name__ == "__main__":
    unittest.main()