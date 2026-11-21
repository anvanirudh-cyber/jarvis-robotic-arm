import unittest

from src.tools.calculator_tool import CalculatorTool


class TestCalculatorTool(unittest.TestCase):

    def setUp(self):
        self.tool = CalculatorTool()

    def test_addition(self):
        result = self.tool.execute({
            "expression": "125 + 25"
        })

        self.assertEqual(result["result"], 150)

    def test_multiplication(self):
        result = self.tool.execute({
            "expression": "124 * 48"
        })

        self.assertEqual(result["result"], 5952)

    def test_complex_expression(self):
        result = self.tool.execute({
            "expression": "(125 + 25) * 4"
        })

        self.assertEqual(result["result"], 600)

    def test_division(self):
        result = self.tool.execute({
            "expression": "125 / 5"
        })

        self.assertEqual(result["result"], 25)

    def test_integer_result_from_float_division(self):
        result = self.tool.execute({
            "expression": "12904 / 4"
        })

        self.assertEqual(result["result"], 3226)
        self.assertIsInstance(result["result"], int)

    def test_division_by_zero(self):
        result = self.tool.execute({
            "expression": "10 / 0"
        })

        self.assertEqual(
            result["error"],
            "division by zero"
        )

    def test_missing_expression(self):
        result = self.tool.execute({})

        self.assertEqual(
            result["error"],
            "Calculator expression must be a string."
        )

    def test_empty_expression(self):
        result = self.tool.execute({
            "expression": ""
        })

        self.assertEqual(
            result["error"],
            "Calculator expression cannot be empty."
        )

    def test_unsupported_expression(self):
        result = self.tool.execute({
            "expression": "hello + 5"
        })

        self.assertEqual(
            result["error"],
            "Unsupported expression"
        )


if __name__ == "__main__":
    unittest.main()