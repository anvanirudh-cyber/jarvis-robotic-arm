import json

from .ai_response import AIResponse


class MLXAdapter:
    def __init__(self, model_name, host, num_ctx=8192, max_tokens=None):
        self.model_name = model_name
        self.num_ctx = num_ctx
        self.max_tokens = max_tokens
        from openai import OpenAI
        self.client = OpenAI(base_url=host, api_key="local-mlx")

    def _create(self, messages, tools, max_tokens, stream=False, response_format=None):
        kwargs = {
            "model": self.model_name,
            "messages": messages,
            "max_tokens": max_tokens if max_tokens is not None else self.max_tokens,
            "stream": stream,
        }
        if response_format is not None:
            kwargs["response_format"] = {"type": "json_schema", "json_schema": {"name": "response", "schema": response_format}}
        if tools:
            kwargs["tools"] = tools
        if "0.6B" in self.model_name:
            kwargs["extra_body"] = {"chat_template_kwargs": {"enable_thinking": False}}
        return self.client.chat.completions.create(**kwargs)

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
                arguments = json.loads(arguments)
            calls.append({
                "function": {
                    "name": function.name,
                    "arguments": arguments,
                }
            })
        return calls

    def generate(self, messages, tools=None, max_tokens=None):
        response = self._create(messages, tools, max_tokens)
        message = response.choices[0].message
        return AIResponse(
            text=message.content or "",
            metadata={"error": False},
            tool_calls=self._tool_calls(message),
        )

    def generate_stream(self, messages, tools=None, max_tokens=None):
        response = self._create(messages, tools, max_tokens, stream=True)
        for chunk in response:
            content = chunk.choices[0].delta.content
            if content:
                yield content
