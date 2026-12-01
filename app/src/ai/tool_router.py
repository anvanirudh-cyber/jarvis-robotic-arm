import json
import logging
import time

from ollama import Client

from src.config import LLM_BACKEND, MLX_ROUTER_MODEL, OLLAMA_HOST, OLLAMA_ROUTER_MODEL


logger = logging.getLogger(__name__)


DEFAULT_ROUTER_MODEL = OLLAMA_ROUTER_MODEL

ROUTES = (
    "none",
    "weather",
    "time",
    "calculator",
    "deep",
)


ROUTER_SYSTEM_PROMPT = """
You are the JARVIS tool router.

Your ONLY job is to classify the user's request into exactly ONE
of these routes:

none
weather
time
calculator

Return JSON only.

Rules:

- Use "weather" only when the user is asking about weather,
  forecast, temperature, conditions, wind, rain, snow, etc.

- Use "time" only when the user is asking what time it is.

- Use "calculator" only when the user explicitly asks to perform
  arithmetic or a mathematical calculation.

- Use "none" for general knowledge questions.

- Use "none" for explanations.

- Use "none" for normal conversation.

- A location by itself does NOT mean weather.

- A number by itself does NOT mean calculator.

- Words such as "capital", "API", "city", "country", "Seattle",
  or "Tennessee" do not determine the route.

- Follow-up requests should use the conversation context.

- If you are uncertain whether a tool is required, choose "none".

- Use "deep" for complex multi-step reasoning, coding or debugging,
  architecture, analysis, or difficult problem-solving.
- Use "none" for normal casual chat and simple factual questions.

Examples:

"What is the capital of Tennessee?"
-> {"route":"none"}

"Explain what an API is."
-> {"route":"none"}

"What's the weather in Seattle?"
-> {"route":"weather"}

"What about tomorrow?"
with previous weather conversation
-> {"route":"weather"}

"What time is it in Seattle?"
-> {"route":"time"}

"124 times 36"
-> {"route":"calculator"}

Return exactly:

{"route":"none"}

or:

{"route":"weather"}

or:

{"route":"time"}

or:

{"route":"calculator"}
"""


class ToolRouter:

    def __init__(
        self,
        model_name=DEFAULT_ROUTER_MODEL,
        host=None,
        client=None,
        adapter=None,
    ):
        self.model_name = MLX_ROUTER_MODEL if adapter is not None and LLM_BACKEND == "mlx" else model_name
        self.adapter = adapter

        if client is not None:
            self.client = client
        else:
            configured_host = (
                host
                if host is not None
                else OLLAMA_HOST
            )
            self.client = Client(host=configured_host)

    def select(
        self,
        message,
        conversation=None,
        previous_tool=None,
    ):
        """
        Classify a user request into one of the supported routes.

        conversation:
            Optional prior conversation context. Kept for compatibility
            with the existing ToolRouter contract and tests.

        previous_tool:
            Optional lightweight signal identifying the most recently
            used tool. This avoids sending the entire conversation when
            Brain already knows the previous tool.
        """

        start = time.perf_counter()

        messages = [
            {
                "role": "system",
                "content": ROUTER_SYSTEM_PROMPT,
            }
        ]

        # ---------------------------------------------------------
        # Existing conversation context
        # ---------------------------------------------------------
        #
        # Keep this because the existing tests and callers already
        # use ToolRouter.select(..., conversation=...).
        #
        if conversation:
            messages.append(
                {
                    "role": "user",
                    "content": (
                        "CONVERSATION CONTEXT:\n"
                        + json.dumps(
                            conversation,
                            separators=(",", ":"),
                        )
                    ),
                }
            )

        # ---------------------------------------------------------
        # Lightweight previous-tool signal
        # ---------------------------------------------------------
        #
        # This is the new optimization.
        #
        # Brain can provide something like:
        #
        #     previous_tool="weather"
        #
        # without having to reconstruct the entire conversation.
        #
        if previous_tool:
            messages.append(
                {
                    "role": "user",
                    "content": (
                        "PREVIOUS TOOL:\n"
                        f"{previous_tool}"
                    ),
                }
            )

        # ---------------------------------------------------------
        # Current request
        # ---------------------------------------------------------

        messages.append(
            {
                "role": "user",
                "content": (
                    "CURRENT USER REQUEST:\n"
                    + message
                ),
            }
        )

        schema = {
            "type": "object",
            "properties": {
                "route": {
                    "type": "string",
                    "enum": list(ROUTES),
                }
            },
            "required": [
                "route"
            ],
            "additionalProperties": False,
        }

        if self.adapter is not None:
            content = self.adapter.generate_json(messages, schema, max_tokens=80)
            response = None
        else:
            response = self.client.chat(
                model=self.model_name,
                messages=messages,
                format=schema,
                think=False,
                options={"num_ctx": 2048, "num_predict": 80},
            )
            content = response.message.content if response and response.message else ""

        elapsed_ms = (
            time.perf_counter() - start
        ) * 1000

        try:
            result = json.loads(content)
        except json.JSONDecodeError as exc:
            raise ValueError(
                "Router returned invalid JSON: "
                f"{content!r}"
            ) from exc

        route = result.get("route")

        if route not in ROUTES:
            raise ValueError(
                "Router returned invalid route: "
                f"{route!r}"
            )

        return {
            "route": route,
            "latency_ms": round(
                elapsed_ms,
                2,
            ),
            "metadata": {
                "model": self.model_name,
                "response_tokens": getattr(
                    response,
                    "eval_count",
                    None,
                ),
                "prompt_tokens": getattr(
                    response,
                    "prompt_eval_count",
                    None,
                ),
            },
        }
