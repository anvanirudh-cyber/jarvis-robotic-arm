import logging
import time

from ollama import Client

from ..config import OLLAMA_HOST
from .ai_response import AIResponse


logger = logging.getLogger(__name__)


class OllamaAdapter:

    def __init__(self, model_name):
        self.model_name = model_name
        self.client = Client(host=OLLAMA_HOST)

        logger.info(
            "Ollama adapter initialized: model=%s host=%s",
            self.model_name,
            OLLAMA_HOST,
        )

    def generate(self, messages, tools):
        start = time.perf_counter()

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

        metadata = {
            "response_time_ms": round(elapsed, 2),
            "load_duration_ms": round(
                response.load_duration / 1_000_000,
                2,
            ),
            "prompt_eval_duration_ms": round(
                response.prompt_eval_duration / 1_000_000,
                2,
            ),
            "eval_duration_ms": round(
                response.eval_duration / 1_000_000,
                2,
            ),
            "prompt_tokens": response.prompt_eval_count,
            "response_tokens": response.eval_count,
            "error": False,
        }

        logger.info(
            "Ollama response completed: "
            "time_ms=%.2f prompt_tokens=%s "
            "response_tokens=%s tool_calls=%d",
            elapsed,
            response.prompt_eval_count,
            response.eval_count,
            len(tool_calls),
        )

        return AIResponse(
            text=content,
            metadata=metadata,
            tool_calls=tool_calls,
        )