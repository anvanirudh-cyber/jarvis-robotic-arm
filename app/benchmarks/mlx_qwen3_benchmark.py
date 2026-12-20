"""Benchmark the cached Qwen3 4B MLX snapshot with evaluation prompts."""

from __future__ import annotations

import argparse
import gc
import importlib.metadata
import json
import os
import platform
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODEL_CACHE = Path.home() / ".cache" / "huggingface" / "hub"
CONTEXT_TOKENS = 8_192
MAX_OUTPUT_TOKENS = 1_500
WARMUP_RUNS = 1
MEASURED_RUNS = 3

MODEL_SPECS = ({
    "name": "Qwen3 4B",
    "model_id": "mlx-community/Qwen3-4B-Instruct-2507-4bit",
    "cache_dir": "models--mlx-community--Qwen3-4B-Instruct-2507-4bit",
},)

# Render the Qwen ChatML prompt explicitly for reproducible runs.
SYSTEM_PROMPT = (
    "You are a helpful assistant. Answer directly and concisely. "
    "Give only the final answer."
)
CHAT_TEMPLATE_NAME = "qwen_chatml_no_thinking_v1"
CHAT_TEMPLATE = (
    "<|im_start|>system\n{system}<|im_end|>\n"
    "<|im_start|>user\n{message}<|im_end|>\n"
    "<|im_start|>assistant\n<think>\n\n</think>\n\n"
)

BENCHMARK_PROMPTS = (
    {
        "name": "smoke",
        "category": "instruction_following",
        "message": "Reply with exactly: JARVIS benchmark ready.",
    },
    {
        "name": "simple_fact",
        "category": "general_assistant",
        "message": "What causes the seasons on Earth? Answer in three sentences.",
    },
    {
        "name": "short_explanation",
        "category": "general_assistant",
        "message": "Explain an API in one concise paragraph.",
    },
    {
        "name": "arithmetic_reasoning",
        "category": "reasoning",
        "message": (
            "A train travels 180 km in 2 hours at a steady speed. "
            "How far does it travel in 3.5 hours? Show the calculation briefly."
        ),
    },
    {
        "name": "code_generation",
        "category": "general_assistant",
        "message": (
            "Write a Python function that returns the first duplicate value "
            "in a list, or None if every value is unique. Include a short example."
        ),
    },
    {
        "name": "summarization",
        "category": "general_assistant",
        "message": (
            "Summarize this in one sentence: A local service accepts requests, "
            "checks them, and sends them to a model. It streams the model's "
            "answer back to the client."
        ),
    },
    {
        "name": "proxy_troubleshooting",
        "category": "technical_troubleshooting",
        "message": (
            "A Python FastAPI endpoint works locally but returns HTTP 502 through "
            "a reverse proxy. Give the first three diagnostic checks in order. "
            "For each, say what result would distinguish the likely causes."
        ),
    },
    {
        "name": "strict_format_instruction",
        "category": "instruction_following",
        "message": (
            "Return exactly three numbered lines. Each line must have a two-word "
            "label, a colon, and one short sentence. Use these labels in order: "
            "Cache State, Network Path, Memory Use. Add no introduction or conclusion."
        ),
    },
)


def resolve_snapshot(spec: dict[str, str]) -> tuple[Path, str]:
    """Resolve an already-cached model. Never resolve a remote model ID."""
    model_dir = MODEL_CACHE / spec["cache_dir"]
    ref_path = model_dir / "refs" / "main"
    if not ref_path.is_file():
        raise FileNotFoundError(f"Cached model ref is missing: {ref_path}")

    snapshot_id = ref_path.read_text(encoding="utf-8").strip()
    snapshot_path = model_dir / "snapshots" / snapshot_id
    if not (snapshot_path / "config.json").is_file():
        raise FileNotFoundError(f"Cached model config is missing: {snapshot_path}")
    if not (snapshot_path / "model.safetensors").is_file():
        raise FileNotFoundError(f"Cached model weights are missing: {snapshot_path}")
    return snapshot_path, snapshot_id


def render_chat_prompt(message: str) -> str:
    """Render the explicit Qwen ChatML text prompt."""
    return CHAT_TEMPLATE.format(system=SYSTEM_PROMPT, message=message)


def prompt_tokens(tokenizer, message: str) -> list[int]:
    rendered = render_chat_prompt(message)
    return tokenizer.encode(rendered, add_special_tokens=False)


def summarize(values: list[float]) -> dict[str, float]:
    return {
        "mean": round(statistics.mean(values), 4),
        "median": round(statistics.median(values), 4),
        "min": round(min(values), 4),
        "max": round(max(values), 4),
    }


def run_generation(model, tokenizer, token_ids: list[int], sampler, mx, stream_generate) -> dict:
    """Run one measured generation and capture stream and memory metrics."""
    mx.reset_peak_memory()
    started = time.perf_counter()
    first_token_at = None
    response_text = []
    output_tokens = 0
    peak_memory_gb = 0.0

    for response in stream_generate(
        model,
        tokenizer,
        token_ids,
        max_tokens=MAX_OUTPUT_TOKENS,
        sampler=sampler,
        max_kv_size=CONTEXT_TOKENS,
    ):
        if first_token_at is None:
            first_token_at = time.perf_counter()
        response_text.append(response.text)
        output_tokens = response.generation_tokens
        peak_memory_gb = max(peak_memory_gb, response.peak_memory)

    finished = time.perf_counter()
    if first_token_at is None:
        raise RuntimeError("MLX returned no generation response")

    decode_seconds = finished - first_token_at
    return {
        "ttft_seconds": round(first_token_at - started, 4),
        "tokens_per_second": round(output_tokens / decode_seconds, 4)
        if decode_seconds > 0
        else 0.0,
        "total_latency_seconds": round(finished - started, 4),
        "output_tokens": output_tokens,
        "peak_memory_gb": round(peak_memory_gb, 4),
        "response": "".join(response_text),
    }


def run_model(spec: dict[str, str], prompts: tuple[dict[str, str], ...]) -> dict:
    snapshot_path, snapshot_id = resolve_snapshot(spec)

    # Absolute local paths plus offline mode prevent model downloads.
    from mlx_lm import load, stream_generate
    from mlx_lm.sample_utils import make_sampler
    import mlx.core as mx

    print(f"Loading {spec['name']} ({snapshot_id})", flush=True)
    load_started = time.perf_counter()
    model, tokenizer = load(str(snapshot_path))
    load_seconds = time.perf_counter() - load_started
    sampler = make_sampler(temp=0.0)
    prompt_results = []

    try:
        for prompt in prompts:
            token_ids = prompt_tokens(tokenizer, prompt["message"])
            total_budget = len(token_ids) + MAX_OUTPUT_TOKENS
            if total_budget > CONTEXT_TOKENS:
                raise ValueError(
                    f"Prompt {prompt['name']} uses {len(token_ids)} tokens; "
                    f"prompt plus output cap exceeds {CONTEXT_TOKENS}."
                )

            for _ in range(WARMUP_RUNS):
                run_generation(model, tokenizer, token_ids, sampler, mx, stream_generate)

            runs = []
            for run_number in range(1, MEASURED_RUNS + 1):
                metrics = run_generation(
                    model, tokenizer, token_ids, sampler, mx, stream_generate
                )
                metrics["run"] = run_number
                runs.append(metrics)

            prompt_results.append(
                {
                    "name": prompt["name"],
                    "category": prompt["category"],
                    "message": prompt["message"],
                    "prompt_tokens": len(token_ids),
                    "context_budget_tokens": CONTEXT_TOKENS,
                    "max_output_tokens": MAX_OUTPUT_TOKENS,
                    "warmup_runs": WARMUP_RUNS,
                    "runs": runs,
                    "summary": {
                        metric: summarize([run[metric] for run in runs])
                        for metric in (
                            "ttft_seconds",
                            "tokens_per_second",
                            "total_latency_seconds",
                            "peak_memory_gb",
                        )
                    },
                }
            )
            print(f"  {prompt['name']}: {MEASURED_RUNS} runs complete", flush=True)

        return {
            "name": spec["name"],
            "model_id": spec["model_id"],
            "snapshot_id": snapshot_id,
            "snapshot_path": str(snapshot_path),
            "load_seconds": round(load_seconds, 4),
            "prompts": prompt_results,
        }
    finally:
        del model, tokenizer
        gc.collect()
        mx.clear_cache()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--smoke",
        action="store_true",
        help="Run one short prompt per model; keep the standard 1 warmup + 3 measured runs.",
    )
    args = parser.parse_args()

    # Force local-only model resolution before importing MLX-LM.
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"

    try:
        mlx_lm_version = importlib.metadata.version("mlx-lm")
        import mlx.core as mx  # noqa: F401
    except Exception as exc:
        parser.error(f"MLX-LM/Metal is unavailable in this environment: {exc}")

    prompts = BENCHMARK_PROMPTS[:1] if args.smoke else BENCHMARK_PROMPTS
    report = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "mlx_lm_version": mlx_lm_version,
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "chat_template_id": CHAT_TEMPLATE_NAME,
        "chat_template": CHAT_TEMPLATE,
        "system_prompt": SYSTEM_PROMPT,
        "context_budget_tokens": CONTEXT_TOKENS,
        "max_output_tokens": MAX_OUTPUT_TOKENS,
        "temperature": 0.0,
        "decoding": "greedy",
        "warmup_runs_per_prompt": WARMUP_RUNS,
        "measured_runs_per_prompt": MEASURED_RUNS,
        "smoke_test": args.smoke,
        "models": [],
    }

    try:
        for spec in MODEL_SPECS:
            report["models"].append(run_model(spec, prompts))
    except Exception as exc:
        report["error"] = f"{type(exc).__name__}: {exc}"
        write_report(report)
        raise

    output_path = write_report(report)
    print(f"Results: {output_path}")
    return 0


def write_report(report: dict) -> Path:
    output_dir = PROJECT_ROOT / "logs"
    output_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    suffix = "_smoke" if report.get("smoke_test") else ""
    output_path = output_dir / f"mlx_qwen3_benchmark{suffix}_{timestamp}.json"
    output_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return output_path


if __name__ == "__main__":
    raise SystemExit(main())
