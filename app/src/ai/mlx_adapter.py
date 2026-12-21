import json
import logging
import re
from contextvars import ContextVar

from .ai_response import AIResponse

logger = logging.getLogger(__name__)
_request_context = ContextVar("mlx_request_context", default=((), ()))


def _request_strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from _request_strings(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from _request_strings(item)


def _safe_validation_fields(body, messages, tools):
    details = body.get("error", body) if isinstance(body, dict) else {}
    if not isinstance(details, dict):
        details = {}

    request_values = [value.casefold() for value in _request_strings((messages, tools)) if value]
    safe_fields = {}
    for field in ("param", "code", "type"):
        value = details.get(field)
        if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_.\[\]-]{1,120}", value):
            continue
        normalized = value.casefold()
        if normalized == "local-mlx" or any(
            normalized in request_value for request_value in request_values
        ):
            continue
        safe_fields[field] = value
    return safe_fields


class MLXAdapter:
    def __init__(self, model_name, host, num_ctx=8192, max_tokens=None):
        self.model_name = model_name
        self.num_ctx = num_ctx
        self.max_tokens = max_tokens
        from openai import OpenAI
        import httpx2
        http_client = httpx2.Client(
            event_hooks={"response": [self._capture_bad_request]},
        )
        self.client = OpenAI(base_url=host, api_key="local-mlx", http_client=http_client)

    @staticmethod
    def _capture_bad_request(response):
        if response.status_code != 400:
            return

        try:
            response.read()
            body = response.json()
        except Exception:
            body = None

        messages, tools = _request_context.get()
        fields = _safe_validation_fields(body, messages, tools)
        logger.warning("MLX returned HTTP 400; safe validation fields: %s", fields)

    def _create(self, messages, tools, max_tokens, stream=False, response_format=None):
        kwargs = {
            "model": self.model_name,
            "messages": messages,
            "stream": stream,
        }
        effective_max_tokens = max_tokens if max_tokens is not None else self.max_tokens
        if effective_max_tokens is not None:
            kwargs["max_tokens"] = effective_max_tokens
        if response_format is not None:
            kwargs["response_format"] = {"type": "json_schema", "json_schema": {"name": "response", "schema": response_format}}
        if tools:
            kwargs["tools"] = tools
        if "0.6B" in self.model_name:
            kwargs["extra_body"] = {"chat_template_kwargs": {"enable_thinking": False}}
        token = _request_context.set((messages, tools))
        try:
            try:
                return self.client.chat.completions.create(**kwargs)
            except Exception as exc:
                status = getattr(exc, "status_code", None)
                status = status if isinstance(status, int) else "unknown"
                logger.warning(
                    "MLX request failed: status=%s error_type=%s tool_count=%s",
                    status,
                    type(exc).__name__,
                    len(tools or []),
                )
                raise
        finally:
            _request_context.reset(token)

    def generate_json(self, messages, schema, max_tokens=None):
        response = self._create(messages, None, max_tokens, response_format=schema)
        return response.choices[0].message.content or ""

    @staticmethod
    def _tool_calls(message):
        calls = []
        for call in message.tool_calls or []:
            function = call.function
            arguments = function.arguments
            if isinstance(arguments, str):
                try:
                    arguments = json.loads(arguments)
                except json.JSONDecodeError:
                    logger.warning("MLX response rejected: phase=tool_arguments reason=invalid_json")
                    raise
            calls.append({
                "function": {
                    "name": function.name,
                    "arguments": arguments,
                }
            })
        return calls

    def generate(self, messages, tools=None, max_tokens=None):
        response = self._create(messages, tools, max_tokens)
        try:
            message = response.choices[0].message
            return AIResponse(
                text=message.content or "",
                metadata={"error": False},
                tool_calls=self._tool_calls(message),
            )
        except Exception as exc:
            if not isinstance(exc, json.JSONDecodeError):
                logger.warning("MLX response rejected: phase=normalization error_type=%s", type(exc).__name__)
            raise

    def generate_stream(self, messages, tools=None, max_tokens=None):
        response = self._create(messages, tools, max_tokens, stream=True)
        for chunk in response:
            content = chunk.choices[0].delta.content
            if content:
                yield content
