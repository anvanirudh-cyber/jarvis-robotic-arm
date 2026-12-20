import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from src.ai.mlx_adapter import MLXAdapter


class TestMLXAdapter(unittest.TestCase):
    def make_adapter(self, max_tokens=None):
        adapter = MLXAdapter.__new__(MLXAdapter)
        adapter.model_name = "test-model"
        adapter.max_tokens = max_tokens
        adapter.client = Mock()
        return adapter

    def test_omits_max_tokens_when_unset(self):
        adapter = self.make_adapter()

        adapter._create([], None, None)

        kwargs = adapter.client.chat.completions.create.call_args.kwargs
        self.assertNotIn("max_tokens", kwargs)

    def test_preserves_numeric_max_tokens(self):
        adapter = self.make_adapter()

        adapter._create([], None, 8)

        kwargs = adapter.client.chat.completions.create.call_args.kwargs
        self.assertEqual(kwargs["max_tokens"], 8)

    def test_tool_calls_returns_function_dictionary(self):
        message = SimpleNamespace(
            tool_calls=[
                SimpleNamespace(
                    function=SimpleNamespace(
                        name="calculator",
                        arguments='{"expression":"2+2"}',
                    ),
                ),
            ],
        )

        self.assertEqual(
            MLXAdapter._tool_calls(message),
            [{"function": {"name": "calculator", "arguments": {"expression": "2+2"}}}],
        )


if __name__ == "__main__":
    unittest.main()
