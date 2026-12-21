"""Run an aggregate-only, labeled benchmark against the local tool router."""

from __future__ import annotations

import argparse
import json
import logging
import statistics
import sys
import time
from collections import Counter
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import urlopen
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.ai.tool_router import APP_TOOL_ARGUMENTS, DEFAULT_ROUTER_MODEL, ROUTES, ToolRouter
from src.ai.tool_request_builder import ToolRequestBuilder
from src.config import MLX_ROUTER_HOST

CASES_PATH = Path(__file__).with_name("tool_router_cases.json")
PREFLIGHT_TIMEOUT_SECONDS = 1.0
FALLBACK_REJECTION_REASONS = (
    "invalid_json",
    "missing_route",
    "malformed_response",
    "unknown_route",
    "malformed_arguments",
    "invalid_field_type",
    "invalid_field_value",
)
FALLBACK_CAUSES = (*FALLBACK_REJECTION_REASONS, "model_api_error")


class RouterUnavailableError(RuntimeError):
    """Local MLX router did not answer the short preflight request."""


class _RouterDiagnosticCapture(logging.Handler):
    """Capture only allowlisted diagnostic categories and exception types."""

    def __init__(self):
        super().__init__(level=logging.INFO)
        self.reason = None
        self.failure_categories = Counter()
        self.exception_types = Counter()

    @staticmethod
    def _exception_type(value):
        if isinstance(value, str) and value.isidentifier() and value.endswith(("Error", "Exception")):
            return value
        return "OtherException"

    def emit(self, record: logging.LogRecord) -> None:
        if record.name == "src.ai.tool_router":
            if record.msg == "Tool route validation failed: outcome=rejected reason=%s":
                if record.args and record.args[0] in FALLBACK_REJECTION_REASONS:
                    self.reason = record.args[0]
                    self.failure_categories[self.reason] += 1
            elif record.msg == "Tool route generation failed: attempt=%s error_type=%s":
                self.failure_categories["model_generation_error"] += 1
                self.exception_types[self._exception_type(record.args[1])] += 1
        elif record.name == "src.ai.mlx_adapter":
            if record.msg == "MLX request failed: status=%s error_type=%s tool_count=%s":
                self.failure_categories["model_request_error"] += 1
                self.exception_types[self._exception_type(record.args[1])] += 1
            elif record.msg == "MLX response rejected: phase=tool_arguments reason=invalid_json":
                self.failure_categories["invalid_tool_arguments"] += 1
            elif record.msg == "MLX response rejected: phase=normalization error_type=%s":
                self.failure_categories["response_normalization_error"] += 1
                self.exception_types[self._exception_type(record.args[0])] += 1
            elif record.msg == "MLX returned HTTP 400; safe validation fields: %s":
                self.failure_categories["http_400_response"] += 1


def check_router_available(host: str = MLX_ROUTER_HOST) -> None:
    """Check the local model endpoint once, with a short timeout."""
    endpoint = host.rstrip("/") + "/models"
    try:
        with urlopen(endpoint, timeout=PREFLIGHT_TIMEOUT_SECONDS):
            return
    except URLError as exc:
        parsed = urlsplit(host)
        address = parsed.netloc or "configured MLX endpoint"
        raise RouterUnavailableError(
            f"Cannot connect to local MLX router at {address}. Start the router and retry."
        ) from None
    except OSError:
        parsed = urlsplit(host)
        address = parsed.netloc or "configured MLX endpoint"
        raise RouterUnavailableError(
            f"Cannot connect to local MLX router at {address}. Start the router and retry."
        ) from None


def load_cases(path: Path = CASES_PATH) -> list[dict]:
    cases = json.loads(path.read_text(encoding="utf-8"))
    if len(cases) != 45:
        raise ValueError("Routing benchmark must contain exactly 45 labeled prompts.")
    for case in cases:
        if case["expected_route"] not in ROUTES:
            raise ValueError("Benchmark contains an unknown expected route.")
        if not isinstance(case["expected_arguments"], dict):
            raise ValueError("Benchmark expected_arguments must be an object.")
    return cases


def percentile(values: list[float], percentage: float) -> float:
    ordered = sorted(values)
    if not ordered:
        return 0.0
    position = (len(ordered) - 1) * percentage / 100
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    weight = position - lower
    return ordered[lower] * (1 - weight) + ordered[upper] * weight


def run_benchmark(
    router,
    cases: list[dict] | None = None,
    *,
    warmup_runs: int = 3,
    measured_runs: int = 5,
) -> dict:
    cases = load_cases() if cases is None else cases
    if warmup_runs < 0 or measured_runs < 1:
        raise ValueError("warmup_runs must be non-negative and measured_runs must be positive.")

    # Warm every labeled prompt; omit warmups from all reported metrics.
    for case in cases:
        for _ in range(warmup_runs):
            try:
                router.select(case["message"])
            except Exception:
                pass

    confusion = {
        route: {predicted: 0 for predicted in (*ROUTES, "fallback")}
        for route in ROUTES
    }
    latencies = []
    exact_matches = 0
    argument_matches = 0
    argument_cases = 0
    fallback_count = 0
    predicted_tool_routes = 0
    valid_tool_arguments = 0
    fallback_causes = {cause: 0 for cause in FALLBACK_CAUSES}
    total = 0
    text_predictions = []

    diagnostic_capture = _RouterDiagnosticCapture()
    diagnostic_loggers = [
        logging.getLogger("src.ai.tool_router"),
        logging.getLogger("src.ai.mlx_adapter"),
    ]
    previous_logger_state = [(item.level, item.propagate) for item in diagnostic_loggers]
    for item in diagnostic_loggers:
        item.addHandler(diagnostic_capture)
        item.setLevel(logging.INFO)
        item.propagate = False

    try:
        for case in cases:
            expected_route = case["expected_route"]
            expected_arguments = case["expected_arguments"]
            for _ in range(measured_runs):
                diagnostic_capture.reason = None
                started = time.perf_counter()
                try:
                    result = router.select(case["message"])
                    predicted_route = result["route"]
                    predicted_arguments = ToolRequestBuilder().build(predicted_route, case["message"])
                    predicted_arguments = predicted_arguments["arguments"] if predicted_arguments else {}
                except Exception:
                    # Keep operational fallback distinct from a normal none route.
                    predicted_route = "fallback"
                    predicted_arguments = {}
                    fallback_count += 1
                    cause = diagnostic_capture.reason or "model_api_error"
                    fallback_causes[cause] += 1
                latencies.append((time.perf_counter() - started) * 1000)
                total += 1

                confusion[expected_route][predicted_route] += 1
                if getattr(router, "route_mode", None) == "text":
                    text_predictions.append({
                        "expected_route": expected_route,
                        "predicted_route": predicted_route,
                        "prompt": case["message"],
                        "correct": predicted_route == expected_route,
                    })
                exact_matches += predicted_route == expected_route and predicted_arguments == expected_arguments
                if expected_route in APP_TOOL_ARGUMENTS:
                    argument_cases += 1
                    argument_matches += predicted_route == expected_route and predicted_arguments == expected_arguments

                if predicted_route in APP_TOOL_ARGUMENTS:
                    predicted_tool_routes += 1
                    try:
                        ToolRouter._validate_app_arguments(predicted_route, predicted_arguments)
                        valid_tool_arguments += 1
                    except (TypeError, ValueError):
                        pass
    finally:
        for item, (previous_level, previous_propagate) in zip(diagnostic_loggers, previous_logger_state):
            item.removeHandler(diagnostic_capture)
            item.setLevel(previous_level)
            item.propagate = previous_propagate

    # Derive accuracy from matrix counts so both report paths use one source.
    correct_routes = sum(confusion[route][route] for route in ROUTES)
    if getattr(router, "route_mode", None) == "text":
        print("Text-mode predictions by expected route:", file=sys.stderr)
        for route in ROUTES:
            route_predictions = [
                item for item in text_predictions if item["expected_route"] == route
            ]
            if not route_predictions:
                continue
            route_correct = sum(item["correct"] for item in route_predictions)
            print(f"\nExpected route: {route}", file=sys.stderr)
            for item in route_predictions:
                status = "CORRECT" if item["correct"] else "INCORRECT"
                print(
                    f"  Expected: {item['expected_route']} | "
                    f"Actual: {item['predicted_route']} | {status}\n"
                    f"  Prompt: {item['prompt']}",
                    file=sys.stderr,
                )
            print(
                f"  Accuracy: {route_correct}/{len(route_predictions)} "
                f"({route_correct / len(route_predictions):.1%})",
                file=sys.stderr,
            )
    return {
        "prompt_count": len(cases),
        "warmups_per_prompt": warmup_runs,
        "measured_runs_per_prompt": measured_runs,
        "measured_calls": total,
        "route_accuracy": {
            "correct": correct_routes,
            "total": total,
            "rate": correct_routes / total if total else 0.0,
        },
        "confusion_matrix": confusion,
        "argument_validity": {
            "valid": valid_tool_arguments,
            "predicted_tool_routes": predicted_tool_routes,
            "rate": valid_tool_arguments / predicted_tool_routes if predicted_tool_routes else 0.0,
        },
        "argument_accuracy": {
            "correct": argument_matches,
            "total": argument_cases,
            "rate": argument_matches / argument_cases if argument_cases else 0.0,
        },
        "exact_match": {
            "correct_route_and_arguments": exact_matches,
            "total": total,
            "rate": exact_matches / total if total else 0.0,
        },
        "fallback_count": fallback_count,
        "fallback_causes": fallback_causes,
        "diagnostics": {
            "failure_categories": dict(sorted(diagnostic_capture.failure_categories.items())),
            "exception_types": dict(sorted(diagnostic_capture.exception_types.items())),
        },
        "latency_ms": {
            "p50": round(percentile(latencies, 50), 2),
            "p95": round(percentile(latencies, 95), 2),
        },
    }


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default=DEFAULT_ROUTER_MODEL)
    args = parser.parse_args(argv)

    try:
        check_router_available()
    except RouterUnavailableError as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(1) from None

    report = run_benchmark(ToolRouter(model_name=args.model))
    report["model"] = args.model
    report["route_mode"] = "text"
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
