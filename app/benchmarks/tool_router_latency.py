import argparse
import statistics
import sys
from pathlib import Path


PROJECT_ROOT = (
    Path(__file__).resolve().parents[1]
)

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(
        0,
        str(PROJECT_ROOT),
    )


from src.ai.tool_router import (
    DEFAULT_ROUTER_MODEL,
    ToolRouter,
)


CASES = [
    {
        "name": "weather",
        "message": (
            "What's the weather in Seattle?"
        ),
        "expected_route": "weather",
    },
    {
        "name": "weather_follow_up_tomorrow",
        "message": "What about tomorrow?",
        "conversation": [
            {
                "role": "user",
                "content": (
                    "What's the weather "
                    "in Seattle?"
                ),
            },
            {
                "role": "assistant",
                "content": (
                    "85°F, partly cloudy."
                ),
            },
        ],
        "expected_route": "weather",
    },
    {
        "name": "weather_new_location",
        "message": "What about Portland?",
        "conversation": [
            {
                "role": "user",
                "content": (
                    "What's the weather "
                    "in Seattle?"
                ),
            },
            {
                "role": "assistant",
                "content": (
                    "85°F, partly cloudy."
                ),
            },
        ],
        "expected_route": "weather",
    },
    {
        "name": "time",
        "message": (
            "What time is it in Seattle?"
        ),
        "expected_route": "time",
    },
    {
        "name": "calculator",
        "message": "124 times 36",
        "expected_route": "calculator",
    },
    {
        "name": "normal_conversation",
        "message": (
            "What is the capital of Tennessee?"
        ),
        "expected_route": "none",
    },
    {
        "name": "explanation",
        "message": (
            "Explain what an API is "
            "in one sentence."
        ),
        "expected_route": "none",
    },
]


def percentile(
    values,
    percentage,
):
    ordered = sorted(values)

    if not ordered:
        return 0.0

    position = (
        (len(ordered) - 1)
        * percentage
        / 100
    )

    lower = int(position)

    upper = min(
        lower + 1,
        len(ordered) - 1,
    )

    if lower == upper:
        return ordered[lower]

    weight = position - lower

    return (
        ordered[lower]
        * (1 - weight)
        + ordered[upper]
        * weight
    )


def summarize(values):

    return {
        "p50": round(
            percentile(
                values,
                50,
            ),
            2,
        ),
        "p95": round(
            percentile(
                values,
                95,
            ),
            2,
        ),
        "avg": round(
            statistics.mean(values),
            2,
        ),
        "max": round(
            max(values),
            2,
        ),
    }


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--model",
        default=DEFAULT_ROUTER_MODEL,
    )

    parser.add_argument(
        "--runs",
        type=int,
        default=5,
    )

    parser.add_argument(
        "--warmup",
        type=int,
        default=1,
    )

    args = parser.parse_args()

    print()

    print(
        "JARVIS Small-Model "
        "Tool Router Benchmark"
    )

    print("-" * 72)

    print(
        f"Model: {args.model}"
    )

    print(
        f"Runs per case: {args.runs}"
    )

    print(
        f"Warm-up: {args.warmup}"
    )

    print(
        "Routes: "
        "none, weather, time, calculator"
    )

    print()

    router = ToolRouter(
        model_name=args.model,
    )

    print(
        "Warming up router..."
    )

    for _ in range(
        args.warmup
    ):
        router.select(
            "What's the weather "
            "in Seattle?"
        )

    print(
        "Warm-up complete."
    )

    all_latencies = []

    total_runs = 0
    correct_routes = 0

    case_results = []

    for case in CASES:

        print()

        print(
            f"Running: {case['name']}"
        )

        print(
            f"Input: {case['message']}"
        )

        latencies = []
        correct = 0

        for run_number in range(
            1,
            args.runs + 1,
        ):

            result = router.select(
                case["message"],
                conversation=case.get(
                    "conversation"
                ),
            )

            latency = result[
                "latency_ms"
            ]

            route = result[
                "route"
            ]

            latencies.append(
                latency
            )

            all_latencies.append(
                latency
            )

            total_runs += 1

            if (
                route
                == case["expected_route"]
            ):
                correct += 1
                correct_routes += 1

            print(
                f"  Run {run_number}: "
                f"{latency:.2f} ms | "
                f"route={route}"
            )

        summary = summarize(
            latencies
        )

        print(
            "  Latency: "
            f"P50={summary['p50']} ms "
            f"P95={summary['p95']} ms "
            f"Avg={summary['avg']} ms "
            f"Max={summary['max']} ms"
        )

        print(
            "  Route accuracy: "
            f"{correct}/{args.runs}"
        )

        case_results.append(
            {
                "name": case["name"],
                "correct": correct,
                "total": args.runs,
                "latencies": latencies,
            }
        )

    overall = summarize(
        all_latencies
    )

    print()

    print("=" * 72)

    print(
        "ROUTER BENCHMARK SUMMARY"
    )

    print("=" * 72)

    print(
        "Latency: "
        f"P50={overall['p50']} ms "
        f"P95={overall['p95']} ms "
        f"Avg={overall['avg']} ms "
        f"Max={overall['max']} ms"
    )

    print(
        "Route accuracy: "
        f"{correct_routes}/{total_runs} "
        f"("
        f"{correct_routes / total_runs * 100:.1f}"
        "%)"
    )

    print()

    print(
        "Per-case results:"
    )

    for result in case_results:

        accuracy = (
            result["correct"]
            / result["total"]
            * 100
        )

        print(
            f"  {result['name']}: "
            f"{result['correct']}/"
            f"{result['total']} "
            f"({accuracy:.1f}%)"
        )

    print()

    print(
        "Benchmark complete."
    )


if __name__ == "__main__":
    main()