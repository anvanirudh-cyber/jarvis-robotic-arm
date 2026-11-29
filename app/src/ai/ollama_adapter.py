import logging
import time

from ollama import Client

from ..config import OLLAMA_HOST
from .ai_response import AIResponse


logger = logging.getLogger(__name__)


class OllamaAdapter:

    def __init__(self, model_name, num_ctx=8192, max_tokens=None):
        self.model_name = model_name
        self.num_ctx = num_ctx
        self.max_tokens = max_tokens
        self.client = Client(host=OLLAMA_HOST)

        logger.info(
            "Ollama adapter initialized: model=%s host=%s",
            self.model_name,
            OLLAMA_HOST,
        )

    def generate(self, messages, tools=None, max_tokens=None):
        start = time.perf_counter()
        limit = max_tokens if max_tokens is not None else self.max_tokens

        logger.debug(
            "Generating response: messages=%d tools=%d",
            len(messages),
            len(tools or []),
        )

        try:
            response = self.client.chat(
                model=self.model_name,
                messages=messages,
                tools=tools,
                think=False,
                keep_alive=-1,
                options={"num_ctx": self.num_ctx, "num_predict": limit},
            )

        except Exception:
            elapsed = (time.perf_counter() - start) * 1000

            logger.exception(
                "Ollama request failed after %.2f ms",
                elapsed,
            )

            return AIResponse(
                text="AI service is currently unavailable.",
                metadata={
                    "response_time_ms": round(elapsed, 2),
                    "error": True,
                },
            )

        elapsed = (time.perf_counter() - start) * 1000

        if response is None or response.message is None:
            logger.error(
                "Ollama returned an empty response"
            )

            return AIResponse(
                text="AI service returned an empty response.",
                metadata={
                    "response_time_ms": round(elapsed, 2),
                    "error": True,
                },
            )

        content = response.message.content or ""
        tool_calls = response.message.tool_calls or []

        load_ms = round((response.load_duration or 0) / 1_000_000, 2)
        prompt_ms = round((response.prompt_eval_duration or 0) / 1_000_000, 2)
        eval_ms = round((response.eval_duration or 0) / 1_000_000, 2)
        metadata = {
            "response_time_ms": round(elapsed, 2),
            "load_duration_ms": load_ms,
            "prompt_eval_duration_ms": prompt_ms,
            "eval_duration_ms": eval_ms,
            "prompt_tokens": response.prompt_eval_count,
            "response_tokens": response.eval_count,
            "error": False,
        }

        logger.info(
            "Ollama response completed: total_ms=%.2f load_ms=%.2f prompt_ms=%.2f eval_ms=%.2f prompt_tokens=%s "
            "response_tokens=%s tool_calls=%d",
            elapsed,
            load_ms,
            prompt_ms,
            eval_ms,
            response.prompt_eval_count,
            response.eval_count,
            len(tool_calls),
        )

        return AIResponse(
            text=content,
            metadata=metadata,
            tool_calls=tool_calls,
        )

    def generate_stream(self, messages, tools=None, max_tokens=None):
        limit = max_tokens if max_tokens is not None else self.max_tokens
        response = self.client.chat(
            model=self.model_name,
            messages=messages,
            tools=tools,
            think=False,
            keep_alive=-1,
            options={"num_ctx": self.num_ctx, "num_predict": limit},
            stream=True,
        )
        for chunk in response:
            content = getattr(getattr(chunk, "message", None), "content", None)
            if content:
                yield content
