import sys
from pathlib import Path

# Add the JARVIS project root to Python's import path.
PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


import argparse
import json
import statistics
import time
from datetime import datetime

from src.ai.ollama_adapter import OllamaAdapter
from src.brain import Brain
from src.config import OLLAMA_MODEL
from src.conversation.conversation import Conversation
from src.memory.memory_manager import MemoryManager
from src.memory.memory_retriever import MemoryRetriever
from src.memory.memory_store import MemoryStore
from src.tools.calculator_tool import CalculatorTool
from src.tools.time_tool import TimeTool
from src.tools.tool_registry import ToolRegistry
from src.tools.weather_tool import WeatherTool


BENCHMARK_CASES = [
    {
        "name": "simple_question",
        "message": "What is the capital of Tennessee?",
    },
    {
        "name": "simple_explanation",
        "message": "Explain what an API is in one sentence.",
    },
    {
        "name": "calculator",
        "message": "124 times 36",
    },
    {
        "name": "time",
        "message": "What time is it in Seattle?",
    },
    {
        "name": "weather",
        "message": "What's the weather in Seattle?",
    },
]


class CountingOllamaAdapter:
    """
    Wraps the real OllamaAdapter and counts every generate()
    call made by JARVIS.

    This is benchmark-only instrumentation. It does not change
    JARVIS behavior.
    """

    def __init__(self, adapter):
        self.adapter = adapter
        self.call_count = 0
        self.calls = []

    def generate(
        self,
        messages,
        tools=None,
    ):
        self.call_count += 1

        call_number = self.call_count

        start = time.perf_counter()

        response = self.adapter.generate(
            messages,
            tools,
        )

        elapsed_ms = (
            time.perf_counter()
            - start
        ) * 1000

        metadata = (
            response.metadata
            or {}
        )

        self.calls.append({
            "call_number": call_number,
            "elapsed_ms": round(
                elapsed_ms,
                2,
            ),
            "response_time_ms": metadata.get(
                "response_time_ms"
            ),
            "prompt_tokens": metadata.get(
                "prompt_tokens"
            ),
            "response_tokens": metadata.get(
                "response_tokens"
            ),
            "tool_call_count": len(
                response.tool_calls or []
            ),
        })

        return response

    def reset(self):
        self.call_count = 0
        self.calls = []


def build_brain(adapter):
    registry = ToolRegistry()

    registry.register(
        "calculator",
        CalculatorTool(),
    )

    registry.register(
        "time",
        TimeTool(),
    )

    registry.register(
        "weather",
        WeatherTool(),
    )

    conversation = Conversation(
        adapter,
        registry,
    )

    memory_store = MemoryStore()

    memory_manager = MemoryManager(
        memory_store,
    )

    memory_retriever = MemoryRetriever(
        memory_store,
    )

    return Brain(
        conversation,
        registry,
        memory_manager,
        memory_retriever,
    )


def percentile(values, percentage):
    if not values:
        return 0

    values = sorted(values)

    position = (
        (len(values) - 1)
        * percentage
        / 100
    )

    lower = int(position)
    upper = min(
        lower + 1,
        len(values) - 1,
    )

    if lower == upper:
        return values[lower]

    weight = position - lower

    return (
        values[lower] * (1 - weight)
        + values[upper] * weight
    )


def summarize(values):
    if not values:
        return {
            "count": 0,
            "min_ms": 0,
            "p50_ms": 0,
            "p95_ms": 0,
            "p99_ms": 0,
            "max_ms": 0,
            "avg_ms": 0,
        }

    return {
        "count": len(values),
        "min_ms": round(
            min(values),
            2,
        ),
        "p50_ms": round(
            percentile(values, 50),
            2,
        ),
        "p95_ms": round(
            percentile(values, 95),
            2,
        ),
        "p99_ms": round(
            percentile(values, 99),
            2,
        ),
        "max_ms": round(
            max(values),
            2,
        ),
        "avg_ms": round(
            statistics.mean(values),
            2,
        ),
    }


def run_case(
    adapter,
    case,
    runs,
):
    results = []

    # One Brain per scenario so conversation context is
    # preserved across the measured runs.
    brain = build_brain(
        adapter
    )

    for run_number in range(
        1,
        runs + 1,
    ):
        adapter.reset()

        start = time.perf_counter()

        response = brain.think(
            case["message"]
        )

        wall_time_ms = (
            time.perf_counter()
            - start
        ) * 1000

        metadata = (
            response.metadata
            or {}
        )

        conversation_messages = len(
            brain.conversation.ledger
        )

        results.append({
            "run": run_number,

            "wall_time_ms": round(
                wall_time_ms,
                2,
            ),

            "response_time_ms": metadata.get(
                "response_time_ms"
            ),

            "load_duration_ms": metadata.get(
                "load_duration_ms"
            ),

            "prompt_eval_duration_ms": metadata.get(
                "prompt_eval_duration_ms"
            ),

            "eval_duration_ms": metadata.get(
                "eval_duration_ms"
            ),

            "prompt_tokens": metadata.get(
                "prompt_tokens"
            ),

            "response_tokens": metadata.get(
                "response_tokens"
            ),

            "conversation_messages": (
                conversation_messages
            ),

            "ollama_call_count": (
                adapter.call_count
            ),

            "ollama_calls": list(
                adapter.calls
            ),

            "response": response.text,
        })

    return results


def print_summary(
    case_name,
    results,
):
    print()
    print("=" * 72)
    print(case_name)
    print("=" * 72)

    time_metrics = [
        (
            "Wall time",
            "wall_time_ms",
        ),
        (
            "Ollama response",
            "response_time_ms",
        ),
        (
            "Model load",
            "load_duration_ms",
        ),
        (
            "Prompt evaluation",
            "prompt_eval_duration_ms",
        ),
        (
            "Response generation",
            "eval_duration_ms",
        ),
    ]

    for label, key in time_metrics:
        values = [
            result[key]
            for result in results
            if result[key] is not None
        ]

        if not values:
            continue

        summary = summarize(
            values
        )

        print(
            f"{label}: "
            f"P50={summary['p50_ms']} ms "
            f"P95={summary['p95_ms']} ms "
            f"Avg={summary['avg_ms']} ms "
            f"Max={summary['max_ms']} ms"
        )

    count_metrics = [
        (
            "Prompt tokens",
            "prompt_tokens",
        ),
        (
            "Response tokens",
            "response_tokens",
        ),
        (
            "Conversation messages",
            "conversation_messages",
        ),
        (
            "Ollama calls",
            "ollama_call_count",
        ),
    ]

    for label, key in count_metrics:
        values = [
            result[key]
            for result in results
            if result[key] is not None
        ]

        if not values:
            continue

        print(
            f"{label}: "
            f"Min={min(values)} "
            f"Max={max(values)} "
            f"Avg={statistics.mean(values):.1f}"
        )

    print()
    print(
        "Ollama call breakdown:"
    )

    for result in results:
        print(
            f"  Run {result['run']}: "
            f"{result['ollama_call_count']} call(s)"
        )

        for call in result["ollama_calls"]:
            print(
                f"    Call {call['call_number']}: "
                f"{call['elapsed_ms']} ms, "
                f"prompt={call['prompt_tokens']}, "
                f"response={call['response_tokens']}, "
                f"tool_calls={call['tool_call_count']}"
            )


def main():
    parser = argparse.ArgumentParser(
        description=(
            "JARVIS brain/LLM latency benchmark "
            "with Ollama call counting"
        )
    )

    parser.add_argument(
        "--runs",
        type=int,
        default=5,
        help=(
            "Number of measured runs "
            "per scenario."
        ),
    )

    parser.add_argument(
        "--warmup",
        type=int,
        default=1,
        help=(
            "Number of warm-up requests "
            "before measurements."
        ),
    )

    args = parser.parse_args()

    print()
    print(
        "JARVIS Brain Latency Benchmark"
    )
    print("-" * 72)
    print(
        f"Model: {OLLAMA_MODEL}"
    )
    print(
        f"Runs: {args.runs}"
    )
    print(
        f"Warm-up: {args.warmup}"
    )
    print()

    real_adapter = OllamaAdapter(
        OLLAMA_MODEL
    )

    adapter = CountingOllamaAdapter(
        real_adapter
    )

    # ---------------------------------------------------------
    # Warm up
    # ---------------------------------------------------------

    print(
        "Warming up model..."
    )

    warmup_brain = build_brain(
        adapter
    )

    for _ in range(
        args.warmup
    ):
        warmup_brain.think(
            "Say hello in one word."
        )

    adapter.reset()

    print(
        "Warm-up complete."
    )

    # ---------------------------------------------------------
    # Run benchmark
    # ---------------------------------------------------------

    report = {
        "timestamp": (
            datetime.now().isoformat()
        ),
        "model": OLLAMA_MODEL,
        "runs": args.runs,
        "warmup": args.warmup,
        "cases": {},
    }

    for case in BENCHMARK_CASES:
        print()
        print(
            f"Running: {case['name']}"
        )
        print(
            f"Input: {case['message']}"
        )

        results = run_case(
            adapter,
            case,
            args.runs,
        )

        report["cases"][
            case["name"]
        ] = {
            "message": case["message"],
            "results": results,
        }

        print_summary(
            case["name"],
            results,
        )

    # ---------------------------------------------------------
    # Save report
    # ---------------------------------------------------------

    logs_dir = (
        PROJECT_ROOT / "logs"
    )

    logs_dir.mkdir(
        exist_ok=True
    )

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S"
    )

    output_file = (
        logs_dir
        / f"brain_latency_{timestamp}.json"
    )

    output_file.write_text(
        json.dumps(
            report,
            indent=2,
        ),
        encoding="utf-8",
    )

    print()
    print("=" * 72)
    print(
        "Benchmark complete."
    )
    print(
        f"Results saved to:"
    )
    print(output_file)
    print("=" * 72)


if __name__ == "__main__":
    main()