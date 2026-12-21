import json
import io
import unittest
from contextlib import redirect_stderr
from unittest.mock import patch

from benchmarks import tool_router_benchmark
from src.ai.tool_request_builder import ToolRequestBuilder
from benchmarks.tool_router_benchmark import (
    RouterUnavailableError,
    check_router_available,
    load_cases,
    run_benchmark,
)


class FakeRouter:
    def __init__(self):
        self.calls = 0

    def select(self, message):
        self.calls += 1
        if message == "secret prompt boom":
            tool_router_benchmark.logging.getLogger("src.ai.tool_router").warning(
                "Tool route generation failed: attempt=%s error_type=%s", 1, "RuntimeError",
            )
            raise RuntimeError("private failure detail")
        if message == "invalid json case":
            tool_router_benchmark.logging.getLogger("src.ai.tool_router").warning(
                "Tool route validation failed: outcome=rejected reason=%s", "invalid_json",
            )
            raise ValueError("Router returned invalid JSON.")
        if message == "invalid response case":
            tool_router_benchmark.logging.getLogger("src.ai.tool_router").warning(
                "Tool route validation failed: outcome=rejected reason=%s", "malformed_response",
            )
            raise ValueError("Router response failed validation.")
        if message.startswith("reject:"):
            reason = message.split(":", 1)[1]
            tool_router_benchmark.logging.getLogger("src.ai.tool_router").warning(
                "Tool route validation failed: outcome=rejected reason=%s", reason,
            )
            raise ValueError("Router response failed validation.")
        if message == "invalid tool arguments":
            return {"route": "apple_mail_search", "arguments": {"contact": "private value"}}
        if message == "secret prompt mail":
            return {"route": "apple_mail_search", "arguments": {"query": "secret argument"}}
        return {"route": "none", "arguments": {}}


class TestToolRouterBenchmark(unittest.TestCase):
    @patch("benchmarks.tool_router_benchmark.urlopen", side_effect=OSError("private network details"))
    def test_preflight_reports_short_connection_error(self, urlopen_mock):
        with self.assertRaises(RouterUnavailableError) as raised:
            check_router_available("http://127.0.0.1:11437/v1")

        self.assertIn("127.0.0.1:11437", str(raised.exception))
        self.assertNotIn("private network details", str(raised.exception))
        urlopen_mock.assert_called_once_with(
            "http://127.0.0.1:11437/v1/models", timeout=1.0,
        )

    @patch("benchmarks.tool_router_benchmark.ToolRouter")
    @patch("benchmarks.tool_router_benchmark.check_router_available", side_effect=RouterUnavailableError(
        "Cannot connect to local MLX router at 127.0.0.1:11437. Start the router and retry."
    ))
    def test_main_exits_without_traceback_or_router_creation(self, preflight, router_class):
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            with self.assertRaises(SystemExit) as raised:
                tool_router_benchmark.main([])

        self.assertEqual(raised.exception.code, 1)
        self.assertEqual(
            stderr.getvalue(),
            "Cannot connect to local MLX router at 127.0.0.1:11437. Start the router and retry.\n",
        )
        self.assertNotIn("Traceback", stderr.getvalue())
        preflight.assert_called_once_with()
        router_class.assert_not_called()

    def test_dataset_has_fifty_labeled_prompts_and_five_per_route(self):
        cases = load_cases()
        counts = {}
        for case in cases:
            counts[case["expected_route"]] = counts.get(case["expected_route"], 0) + 1

        self.assertEqual(len(cases), 45)
        self.assertEqual(set(counts.values()), {5})

    def test_expected_arguments_match_deterministic_builder(self):
        builder = ToolRequestBuilder()
        for case in load_cases():
            with self.subTest(route=case["expected_route"], message=case["message"]):
                request = builder.build(case["expected_route"], case["message"])
                arguments = request["arguments"] if request else {}
                self.assertEqual(arguments, case["expected_arguments"])

    def test_reports_metrics_and_keeps_case_content_out(self):
        secret = "secret prompt"
        cases = [
            {"message": secret + " mail", "expected_route": "apple_mail_search", "expected_arguments": {"query": "secret argument"}},
            {"message": secret + " none", "expected_route": "none", "expected_arguments": {}},
            {"message": secret + " boom", "expected_route": "weather", "expected_arguments": {}},
        ]
        router = FakeRouter()

        report = run_benchmark(router, cases, warmup_runs=3, measured_runs=5)
        serialized = json.dumps(report)

        self.assertEqual(router.calls, 24)
        self.assertEqual(report["measured_calls"], 15)
        self.assertEqual(report["route_accuracy"], {"correct": 10, "total": 15, "rate": 10 / 15})
        self.assertEqual(report["confusion_matrix"]["weather"]["fallback"], 5)
        self.assertEqual(report["confusion_matrix"]["none"]["none"], 5)
        self.assertEqual(report["argument_validity"], {
            "valid": 5, "predicted_tool_routes": 5, "rate": 1.0,
        })
        self.assertEqual(report["exact_match"]["correct_route_and_arguments"], 5)
        self.assertEqual(report["fallback_count"], 5)
        self.assertEqual(report["fallback_causes"], {
            "invalid_json": 0,
            "missing_route": 0,
            "malformed_response": 0,
            "unknown_route": 0,
            "malformed_arguments": 0,
            "invalid_field_type": 0,
            "invalid_field_value": 0,
            "model_api_error": 5,
        })
        self.assertEqual(report["diagnostics"], {
            "failure_categories": {"model_generation_error": 5},
            "exception_types": {"RuntimeError": 5},
        })
        matrix_total = sum(sum(row.values()) for row in report["confusion_matrix"].values())
        matrix_correct = sum(report["confusion_matrix"][route][route] for route in report["confusion_matrix"])
        self.assertEqual(matrix_total, report["route_accuracy"]["total"])
        self.assertEqual(matrix_correct, report["route_accuracy"]["correct"])
        self.assertEqual(report["route_accuracy"]["rate"], matrix_correct / matrix_total)
        self.assertGreaterEqual(report["latency_ms"]["p95"], report["latency_ms"]["p50"])
        self.assertNotIn(secret, serialized)
        self.assertNotIn("secret argument", serialized)

    def test_argument_validity_covers_predicted_tools_and_separates_rejection_reasons(self):
        cases = [
            {"message": "secret prompt mail", "expected_route": "none", "expected_arguments": {}},
            {"message": "invalid tool arguments", "expected_route": "none", "expected_arguments": {}},
            {"message": "secret prompt boom", "expected_route": "none", "expected_arguments": {}},
            {"message": "secret prompt none", "expected_route": "none", "expected_arguments": {}},
        ]
        cases.extend(
            {"message": "reject:" + reason, "expected_route": "none", "expected_arguments": {}}
            for reason in tool_router_benchmark.FALLBACK_REJECTION_REASONS
        )

        report = run_benchmark(FakeRouter(), cases, warmup_runs=0, measured_runs=1)

        self.assertEqual(report["argument_validity"], {
            "valid": 2, "predicted_tool_routes": 2, "rate": 1.0,
        })
        self.assertEqual(report["fallback_count"], 8)
        self.assertEqual(report["fallback_causes"], {
            "invalid_json": 1,
            "missing_route": 1,
            "malformed_response": 1,
            "unknown_route": 1,
            "malformed_arguments": 1,
            "invalid_field_type": 1,
            "invalid_field_value": 1,
            "model_api_error": 1,
        })
        self.assertEqual(report["confusion_matrix"]["none"]["none"], 1)
        self.assertEqual(report["confusion_matrix"]["none"]["fallback"], 8)

    def test_diagnostics_capture_adapter_categories_without_private_text(self):
        class AdapterFailureRouter:
            def select(self, message):
                tool_router_benchmark.logging.getLogger("src.ai.mlx_adapter").warning(
                    "MLX request failed: status=%s error_type=%s tool_count=%s", 400, "APIStatusError", 1,
                )
                tool_router_benchmark.logging.getLogger("src.ai.tool_router").warning(
                    "Tool route generation failed: attempt=%s error_type=%s", 1, "APIStatusError",
                )
                raise RuntimeError("secret response text")

        report = run_benchmark(AdapterFailureRouter(), [
            {"message": "secret prompt", "expected_route": "none", "expected_arguments": {}},
        ], warmup_runs=0, measured_runs=1)
        serialized = json.dumps(report)
        self.assertEqual(report["diagnostics"], {
            "failure_categories": {"model_generation_error": 1, "model_request_error": 1},
            "exception_types": {"APIStatusError": 2},
        })
        self.assertNotIn("secret", serialized)
        self.assertNotIn("400", serialized)


if __name__ == "__main__":
    unittest.main()
