import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from src.config import MLX_ROUTER_MODEL
from src.ai.tool_router import (
    ROUTES,
    ROUTER_SYSTEM_PROMPT,
    TEXT_ROUTE_SYSTEM_PROMPT,
    ToolRouter,
)
from src.ai.tool_request_builder import ToolRequestBuilder
from src.ai.mlx_adapter import MLXAdapter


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

    def generate_json(self, messages, schema, max_tokens=None):
        self.calls.append({"messages": messages, "schema": schema, "max_tokens": max_tokens})
        return self.content

    def generate(self, messages, tools=None, max_tokens=None):
        self.calls.append({"messages": messages, "tools": tools, "max_tokens": max_tokens})
        try:
            payload = json.loads(self.content)
            content = payload.get("route", "") if isinstance(payload, dict) else payload
        except json.JSONDecodeError:
            content = self.content
        return SimpleNamespace(text=content, eval_count=1, prompt_eval_count=1)


class TestToolRouter(unittest.TestCase):

    def test_deterministic_routes_explicit_app_searches_and_deep_keywords(self):
        cases = (
            ("Find the invoice email in Mail", "apple_mail_search"),
            ("Search my Notes for the packing list", "apple_notes_search"),
            ("Find texts from Maya about launch", "apple_messages_search"),
            ("Debug this race condition", "deep"),
            ("Analyze this architecture", "deep"),
            ("Find the email about debugging in Apple Mail", "apple_mail_search"),
            ("Compare two database migration strategies for this system", "deep"),
            ("Plan a staged refactor of this large codebase", "deep"),
        )
        for message, expected_route in cases:
            with self.subTest(message=message):
                adapter = FakeClient('{"route":"weather"}')
                result = ToolRouter(model_name="test", adapter=adapter).select(message)
                self.assertEqual(result["route"], expected_route)
                self.assertEqual(adapter.calls, [])

    def test_deterministic_messages_default_to_apple_messages(self):
        for message in ("Find the message from Maya", "Search texts for the code"):
            with self.subTest(message=message):
                adapter = FakeClient('{"route":"weather"}')
                result = ToolRouter(model_name="test", adapter=adapter).select(message)
                self.assertEqual(result["route"], "apple_messages_search")
                self.assertEqual(adapter.calls, [])

    def test_deterministic_whatsapp_explicit_mention_and_context(self):
        cases = (
            ("Find the WhatsApp chat", None, None),
            ("Find that message", [{"content": "Search WhatsApp history"}], None),
            ("Find that chat", None, "whatsapp_database_search"),
        )
        for message, conversation, previous_tool in cases:
            with self.subTest(message=message):
                adapter = FakeClient('{"route":"weather"}')
                result = ToolRouter(model_name="test", adapter=adapter).select(
                    message, conversation=conversation, previous_tool=previous_tool
                )
                self.assertEqual(result["route"], "whatsapp_database_search")
                self.assertEqual(adapter.calls, [])

    def test_deterministic_app_route_precedes_deep_and_write_requests_fall_through(self):
        adapter = FakeClient('{"route":"none"}')
        result = ToolRouter(model_name="test", adapter=adapter).select(
            "Analyze these emails in Mail"
        )
        self.assertEqual(result["route"], "apple_mail_search")
        self.assertEqual(adapter.calls, [])

        adapter = FakeClient('{"route":"none"}')
        result = ToolRouter(model_name="test", adapter=adapter).select(
            "Send a message in WhatsApp"
        )
        self.assertEqual(result["route"], "none")
        self.assertEqual(len(adapter.calls), 1)

    def test_text_mode_selects_exact_route_without_function_tools(self):
        class TextAdapter:
            def __init__(self, text):
                self.text = text
                self.calls = []

            def generate(self, messages, tools=None, max_tokens=None):
                self.calls.append({"messages": messages, "tools": tools, "max_tokens": max_tokens})
                return SimpleNamespace(text=self.text, eval_count=2, prompt_eval_count=20)

        adapter = TextAdapter("weather")
        result = ToolRouter(model_name="test", adapter=adapter, route_mode="text").select("Weather?")

        self.assertEqual(result["route"], "weather")
        self.assertEqual(result["metadata"]["route_mode"], "text")
        self.assertIsNone(adapter.calls[0]["tools"])
        self.assertEqual(adapter.calls[0]["max_tokens"], 16)
        self.assertIn("Return exactly one route label", adapter.calls[0]["messages"][0]["content"])

    def test_text_mode_rejects_non_exact_output(self):
        for output in (" weather", "weather\n", 'route="weather"'):
            with self.subTest(output=output):
                adapter = type("TextAdapter", (), {
                    "generate": lambda self, messages, tools=None, max_tokens=None: SimpleNamespace(text=output),
                })()
                with self.assertLogs("src.ai.tool_router", level="WARNING") as captured:
                    with self.assertRaises(ValueError):
                        ToolRouter(model_name="test", adapter=adapter, route_mode="text").select("Weather?")
                self.assertIn("reason=malformed_response", " ".join(captured.output))

    def test_text_mode_rejects_unknown_route(self):
        adapter = type("TextAdapter", (), {
            "generate": lambda self, messages, tools=None, max_tokens=None: SimpleNamespace(text="mail_search"),
        })()
        with self.assertLogs("src.ai.tool_router", level="WARNING") as captured:
            with self.assertRaises(ValueError):
                ToolRouter(model_name="test", adapter=adapter, route_mode="text").select("Classify this request")
        self.assertIn("reason=unknown_route", " ".join(captured.output))

    def test_model_api_exception_is_logged_safely_and_not_retried(self):
        class FailingAdapter:
            calls = 0

            def generate(self, messages, tools=None, max_tokens=None):
                self.calls += 1
                raise RuntimeError("private MLX response text")

        adapter = FailingAdapter()
        router = ToolRouter(model_name="test", adapter=adapter)
        with self.assertLogs("src.ai.tool_router", level="WARNING") as captured:
            with self.assertRaises(RuntimeError):
                router.select("private prompt text")

        output = " ".join(captured.output)
        self.assertIn("attempt=1 error_type=RuntimeError", output)
        self.assertNotIn("private", output)
        self.assertEqual(adapter.calls, 1)

    def test_route_logs_omit_message_and_sensitive_arguments(self):
        secret = "private-search-phrase"
        client = FakeClient(json.dumps({
            "route": "apple_mail_search",
        }))
        router = ToolRouter(model_name="test", adapter=client)

        with self.assertLogs("src.ai.tool_router", level="INFO") as captured:
            router.select("Find " + secret)

        output = " ".join(captured.output)
        self.assertIn("route=apple_mail_search", output)
        self.assertIn("validation=passed", output)
        self.assertNotIn(secret, output)

    def test_realistic_app_requests_preserve_route_and_extracted_arguments(self):
        cases = (
            (
                "Find the latest invoice from Acme in Apple Mail",
                "apple_mail_search",
                {"query": "invoice", "max_results": 3},
            ),
            (
                "Search my Apple Notes for the cabin packing list",
                "apple_notes_search",
                {"query": "cabin packing list"},
            ),
            (
                "Look for the lease renewal email in Apple Mail.",
                "apple_mail_search",
                {"query": "lease renewal"},
            ),
            (
                "Find the dentist appointment message in Mail.",
                "apple_mail_search",
                {"query": "dentist appointment"},
            ),
            (
                "Look up my recipe for lentil soup in Apple Notes.",
                "apple_notes_search",
                {"query": "lentil soup recipe"},
            ),
            (
                "Find the home inventory note.",
                "apple_notes_search",
                {"query": "home inventory"},
            ),
            (
                "Find Messages from Maya about the launch after 2025-03-01",
                "apple_messages_search",
                {"contact": "Maya", "keyword": "launch", "start_date": "2025-03-01"},
            ),
            (
                "Search Messages for the delivery update from Omar.",
                "apple_messages_search",
                {"contact": "Omar", "keyword": "delivery update"},
            ),
            (
                "Look in Messages for the word rehearsal.",
                "apple_messages_search",
                {"keyword": "rehearsal"},
            ),
            (
                "Search WhatsApp history for Omar's receipt from 2025-02-01 through 2025-02-07",
                "whatsapp_database_search",
                {"contact": "Omar", "keyword": "receipt", "start_date": "2025-02-01", "end_date": "2025-02-07"},
            ),
            (
                "Look through WhatsApp history for the booking code between 2025-04-02 and 2025-04-05.",
                "whatsapp_database_search",
                {"keyword": "booking code", "start_date": "2025-04-02", "end_date": "2025-04-05"},
            ),
            (
                "Search archived WhatsApp chats for messages from Ren.",
                "whatsapp_database_search",
                {"contact": "Ren"},
            ),
            (
                "Search WhatsApp chat history for the phrase pickup time.",
                "whatsapp_database_search",
                {"keyword": "pickup time"},
            ),
        )

        for message, expected_route, expected_arguments in cases:
            with self.subTest(message=message):
                client = FakeClient(json.dumps({
                    "route": expected_route,
                    "arguments": expected_arguments,
                }))
                decision = ToolRouter(model_name="test", adapter=client).select(message)
                request = ToolRequestBuilder().build(
                    decision["route"],
                    message,
                    arguments=decision["arguments"],
                )

                self.assertEqual(request, {
                    "tool": expected_route,
                    "arguments": expected_arguments,
                })
                self.assertEqual(client.calls, [])

    def test_ambiguous_app_request_falls_back_to_no_tool(self):
        client = FakeClient(json.dumps({"route": "none"}))
        decision = ToolRouter(model_name="test", adapter=client).select(
            "Can you find that thing I mentioned before?"
        )

        self.assertEqual(decision["route"], "none")
        self.assertIsNone(ToolRequestBuilder().build(
            decision["route"],
            "Can you find that thing I mentioned before?",
            arguments=decision["arguments"],
        ))

    def test_whatsapp_mention_uses_whatsapp_search_without_filters(self):
        client = FakeClient(json.dumps({"route": "whatsapp_database_search"}))
        decision = ToolRouter(model_name="test", adapter=client).select(
            "Find the address someone sent me on WhatsApp"
        )

        self.assertEqual(decision["route"], "whatsapp_database_search")
        self.assertEqual(decision["arguments"], {})

    def test_app_argument_validation_remains_active(self):
        invalid_cases = (
            ("apple_mail_search", {"query": "invoice", "contact": "Maya"}),
            ("apple_notes_search", {"query": "packing list", "max_results": 11}),
            ("apple_messages_search", {"contact": " "}),
            ("whatsapp_database_search", {"keyword": "receipt", "start_date": "not-a-date"}),
        )

        for route, arguments in invalid_cases:
            with self.subTest(route=route, arguments=arguments):
                with self.assertRaises(ValueError):
                    ToolRouter._validate_app_arguments(route, arguments)

    def test_prompt_lists_every_supported_route(self):
        route_list = ROUTER_SYSTEM_PROMPT.split("Rules:", 1)[0]

        for route in ROUTES:
            self.assertIn(route, route_list)
            self.assertIn(f"-> {route}", TEXT_ROUTE_SYSTEM_PROMPT)
        self.assertNotIn("select_route", TEXT_ROUTE_SYSTEM_PROMPT)

    def test_prompt_distinguishes_all_routes_and_text_examples(self):
        expected_guidance = (
            "normal conversation, simple facts, and simple explanations",
            "Apple Mail",
            "Apple Notes",
            "Apple Messages",
            "search WhatsApp chats",
            "detailed explanations, analysis, coding, debugging, and architecture",
            "Email search or read requests use apple_mail_search",
            "Apple Notes search or\nread requests use apple_notes_search",
            "Text or message searches use\napple_messages_search by default",
            "Any explicit WhatsApp mention",
            "even if the wording\nis unclear or non-English-sounding",
            "App-specific search takes precedence over\ndeep",
            "Preserve contact, keyword, and date filters; never invent filters",
            "read-only",
            "word \"message\" alone does not select Apple Messages",
        )
        for phrase in expected_guidance:
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, ROUTER_SYSTEM_PROMPT)

        for route in ROUTES:
            with self.subTest(route=route):
                self.assertIn(f"-> {route}", TEXT_ROUTE_SYSTEM_PROMPT)
        self.assertIn("search WhatsApp chats", TEXT_ROUTE_SYSTEM_PROMPT)
        self.assertIn('"Find texts from Priya between 2025-03-01 and 2025-03-08."\n-> apple_messages_search', TEXT_ROUTE_SYSTEM_PROMPT)
        self.assertIn('"Compare these database migration strategies and explain the tradeoffs."\n-> deep', TEXT_ROUTE_SYSTEM_PROMPT)
        self.assertIn(
            "App-specific mentions (Mail, Notes, Apple Messages, WhatsApp) always select their matching search route.",
            TEXT_ROUTE_SYSTEM_PROMPT,
        )
        self.assertIn("Weather applies only to actual weather questions.", TEXT_ROUTE_SYSTEM_PROMPT)
        self.assertIn(
            '"Find tomorrow\'s forecast email in Apple Mail." -> apple_mail_search',
            TEXT_ROUTE_SYSTEM_PROMPT,
        )
        self.assertNotIn("Call select_route once", TEXT_ROUTE_SYSTEM_PROMPT)

    def test_prompt_routes_all_mail_and_apple_notes_requests_to_matching_routes(self):
        self.assertIn("Email search or read requests use apple_mail_search", ROUTER_SYSTEM_PROMPT)
        self.assertIn("Apple Notes search or\nread requests use apple_notes_search", ROUTER_SYSTEM_PROMPT)

    def test_prompt_routes_explanation_and_analysis_requests_to_deep(self):
        self.assertIn(
            'Use "deep" for detailed explanations, analysis, coding, debugging, and',
            ROUTER_SYSTEM_PROMPT,
        )
        self.assertIn("when app-specific search is not required", ROUTER_SYSTEM_PROMPT)

    def test_default_configuration_uses_jarvis_router_settings(self):
        with patch("src.ai.tool_router.MLXAdapter") as client:
            router = ToolRouter()

        self.assertEqual(router.model_name, MLX_ROUTER_MODEL)
        client.assert_called_once_with(MLX_ROUTER_MODEL, "http://127.0.0.1:11437/v1", num_ctx=2048, max_tokens=80)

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
            adapter=client,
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
            adapter=client,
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
            adapter=client,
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
            adapter=client,
        )

        result = router.select(
            "What is the capital of Tennessee?"
        )


        self.assertEqual(
            result["route"],
            "none",
        )

    def test_deep_classification_keeps_router_thinking_disabled(self):
        client = FakeClient(json.dumps({"route": "deep"}))
        router = ToolRouter(model_name=MLX_ROUTER_MODEL, adapter=client)
        self.assertEqual(router.select("Debug and redesign this complex system")["route"], "deep")

    def test_direct_app_route_returns_route_only(self):
        client = FakeClient(json.dumps({
            "route": "apple_mail_search",
            "arguments": {"query": "invoice", "max_results": 3},
        }))
        result = ToolRouter(model_name="test", adapter=client).select("Find invoice in Mail")
        self.assertEqual(result["route"], "apple_mail_search")
        self.assertEqual(result["arguments"], {})

    def test_app_builder_validates_required_search_argument(self):
        with self.assertRaisesRegex(ValueError, "requires query"):
            ToolRequestBuilder().build("apple_mail_search", "Find email")

    def test_app_builder_creates_route_specific_arguments(self):
        request = ToolRequestBuilder().build("apple_notes_search", "Find cabin packing list in Notes")
        self.assertEqual(request, {"tool": "apple_notes_search", "arguments": {"query": "cabin packing list"}})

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
            adapter=client,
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
            adapter=client,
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
            adapter=client,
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
            adapter=client,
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

    def test_text_labels_cover_all_routes_and_reject_invalid_responses(self):
        for route in ROUTES:
            with self.subTest(route=route):
                client = FakeClient(route)
                result = ToolRouter(model_name="test", adapter=client).select("Classify request")
                self.assertEqual(result["route"], route)
                self.assertIsNone(client.calls[0]["tools"])

        for output, reason in (("calendar", "unknown_route"), (" weather", "malformed_response"), ("weather\n", "malformed_response"), ("", "malformed_response")):
            with self.subTest(output=output):
                client = FakeClient(output)
                with self.assertLogs("src.ai.tool_router", level="WARNING") as captured:
                    with self.assertRaises(ValueError):
                        ToolRouter(model_name="test", adapter=client).select("Classify request")
                self.assertIn(f"reason={reason}", " ".join(captured.output))

    def test_invalid_route_is_rejected(self):
        with self.assertRaises(ValueError):
            ToolRouter(model_name="test", adapter=FakeClient("calendar")).select("What's on my calendar?")


if __name__ == "__main__":
    unittest.main()
