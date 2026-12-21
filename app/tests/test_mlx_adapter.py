import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from src.ai.mlx_adapter import MLXAdapter


class TestMLXAdapterDiagnostics(unittest.TestCase):
    def test_request_failure_logs_only_status_type_and_tool_count(self):
        adapter = object.__new__(MLXAdapter)
        adapter.model_name = "test-model"
        adapter.max_tokens = 80
        failure = RuntimeError("private prompt and response details")
        failure.status_code = 400
        create = Mock(side_effect=failure)
        adapter.client = SimpleNamespace(
            chat=SimpleNamespace(completions=SimpleNamespace(create=create))
        )
        tool = {"type": "function", "function": {"name": "select_route"}}

        with self.assertLogs("src.ai.mlx_adapter", level="WARNING") as captured:
            with self.assertRaises(RuntimeError):
                adapter._create([{"role": "user", "content": "private prompt"}], [tool], 80)

        output = " ".join(captured.output)
        self.assertIn("status=400", output)
        self.assertIn("error_type=RuntimeError", output)
        self.assertIn("tool_count=1", output)
        self.assertNotIn("private", output)
        self.assertNotIn("response details", output)

    def test_invalid_tool_arguments_log_reason_without_payload(self):
        adapter = object.__new__(MLXAdapter)
        adapter._create = lambda *args, **kwargs: SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(
                content=None,
                tool_calls=[SimpleNamespace(function=SimpleNamespace(
                    name="select_route", arguments="secret-not-json"
                ))],
            ))]
        )

        with self.assertLogs("src.ai.mlx_adapter", level="WARNING") as captured:
            with self.assertRaises(ValueError):
                adapter.generate([], tools=[{"type": "function"}], max_tokens=80)

        output = " ".join(captured.output)
        self.assertIn("phase=tool_arguments reason=invalid_json", output)
        self.assertNotIn("secret-not-json", output)
