import json
import unittest
from unittest.mock import patch

from src.config import OLLAMA_HOST, OLLAMA_ROUTER_MODEL
from src.ai.tool_router import (
    ROUTES,
    ToolRouter,
)


class FakeMessage:

    def __init__(self, content):
        self.content = content


class FakeResponse:

    def __init__(self, content):
        self.message = FakeMessage(content)
        self.eval_count = 5
        self.prompt_eval_count = 10


class FakeClient:

    def __init__(self, content):
        self.content = content
        self.calls = []

    def chat(self, **kwargs):
        self.calls.append(kwargs)
        return FakeResponse(self.content)


class TestToolRouter(unittest.TestCase):

    def test_default_configuration_uses_jarvis_router_settings(self):
        with patch("src.ai.tool_router.Client") as client:
            router = ToolRouter()

        self.assertEqual(router.model_name, OLLAMA_ROUTER_MODEL)
        client.assert_called_once_with(host=OLLAMA_HOST)

    def test_weather(self):
        client = FakeClient(
            json.dumps(
                {
                    "route": "weather",
                }
            )
        )

        router = ToolRouter(
            model_name="test",
            client=client,
        )

        result = router.select(
            "What's the weather in Seattle?"
        )

        self.assertEqual(
            result["route"],
            "weather",
        )

    def test_time(self):
        client = FakeClient(
            json.dumps(
                {
                    "route": "time",
                }
            )
        )

        router = ToolRouter(
            model_name="test",
            client=client,
        )

        result = router.select(
            "What time is it in Seattle?"
        )

        self.assertEqual(
            result["route"],
            "time",
        )

    def test_calculator(self):
        client = FakeClient(
            json.dumps(
                {
                    "route": "calculator",
                }
            )
        )

        router = ToolRouter(
            model_name="test",
            client=client,
        )

        result = router.select(
            "124 times 36"
        )

        self.assertEqual(
            result["route"],
            "calculator",
        )

    def test_general_question_is_none(self):
        client = FakeClient(
            json.dumps(
                {
                    "route": "none",
                }
            )
        )

        router = ToolRouter(
            model_name="test",
            client=client,
        )

        result = router.select(
            "What is the capital of Tennessee?"
        )

        self.assertFalse(client.calls[0]["think"])

        self.assertEqual(
            result["route"],
            "none",
        )

    def test_deep_classification_keeps_router_thinking_disabled(self):
        client = FakeClient(json.dumps({"route": "deep"}))
        router = ToolRouter(model_name="qwen3.5:0.8b", client=client)
        self.assertEqual(router.select("Debug and redesign this complex system")["route"], "deep")
        self.assertFalse(client.calls[0]["think"])

    def test_explanation_is_none(self):
        client = FakeClient(
            json.dumps(
                {
                    "route": "none",
                }
            )
        )

        router = ToolRouter(
            model_name="test",
            client=client,
        )

        result = router.select(
            "Explain what an API is."
        )

        self.assertEqual(
            result["route"],
            "none",
        )

    def test_weather_follow_up(self):
        client = FakeClient(
            json.dumps(
                {
                    "route": "weather",
                }
            )
        )

        router = ToolRouter(
            model_name="test",
            client=client,
        )

        result = router.select(
            "What about tomorrow?",
            conversation=[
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
        )

        self.assertEqual(
            result["route"],
            "weather",
        )

    def test_weather_location_follow_up(self):
        client = FakeClient(
            json.dumps(
                {
                    "route": "weather",
                }
            )
        )

        router = ToolRouter(
            model_name="test",
            client=client,
        )

        result = router.select(
            "What about Portland?",
            conversation=[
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
        )

        self.assertEqual(
            result["route"],
            "weather",
        )

    def test_context_is_sent(self):
        client = FakeClient(
            json.dumps(
                {
                    "route": "weather",
                }
            )
        )

        router = ToolRouter(
            model_name="test",
            client=client,
        )

        router.select(
            "What about tomorrow?",
            conversation=[
                {
                    "role": "user",
                    "content": (
                        "What's the weather "
                        "in Seattle?"
                    ),
                },
            ],
        )

        self.assertEqual(
            len(client.calls),
            1,
        )

        messages = (
            client.calls[0]["messages"]
        )

        self.assertIn(
            "CONVERSATION CONTEXT:",
            messages[1]["content"],
        )

    def test_schema_contains_only_route(self):
        client = FakeClient(
            json.dumps(
                {
                    "route": "none",
                }
            )
        )

        router = ToolRouter(
            model_name="test",
            client=client,
        )

        router.select(
            "Hello"
        )

        schema = client.calls[0]["format"]

        self.assertEqual(
            list(
                schema["properties"].keys()
            ),
            ["route"],
        )

        self.assertEqual(
            schema["properties"]["route"][
                "enum"
            ],
            list(ROUTES),
        )

    def test_invalid_route_is_rejected(self):
        client = FakeClient(
            json.dumps(
                {
                    "route": "calendar",
                }
            )
        )

        router = ToolRouter(
            model_name="test",
            client=client,
        )

        with self.assertRaises(
            ValueError
        ):
            router.select(
                "What's on my calendar?"
            )

    def test_invalid_json_is_rejected(self):
        client = FakeClient(
            "not valid json"
        )

        router = ToolRouter(
            model_name="test",
            client=client,
        )

        with self.assertRaises(
            ValueError
        ):
            router.select(
                "Hello"
            )


if __name__ == "__main__":
    unittest.main()
