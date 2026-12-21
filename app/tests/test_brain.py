import unittest
from unittest.mock import Mock

from src.ai.ai_response import AIResponse
from src.ai.tool_router import ToolRouter
from src.brain import Brain


class TestBrain(unittest.TestCase):

    def setUp(self):
        self.conversation = Mock()
        self.tool_registry = Mock()

        self.memory_manager = Mock()
        self.memory_manager.has_pending.return_value = False
        self.memory_manager.detect_candidate.return_value = None

        self.memory_retriever = Mock()
        self.memory_retriever.retrieve.return_value = []

        self.calculator = Mock()
        self.weather = Mock()
        self.mail = Mock()

        self.tool_registry.get.side_effect = (
            lambda name: (
                self.calculator
                if name == "calculator"
                else self.weather
                if name == "weather"
                else self.mail
                if name == "apple_mail_search"
                else None
            )
        )

        self.tool_router = Mock()
        self.tool_router.select.return_value = {
            "route": "none",
            "latency_ms": 0,
            "metadata": {},
        }

        self.brain = Brain(
            self.conversation,
            self.tool_registry,
            self.memory_manager,
            self.memory_retriever,
            tool_router=self.tool_router,
        )

    # =========================================================
    # Normal response
    # =========================================================

    def test_normal_response(self):
        response = AIResponse(
            text="Hello!",
            metadata={
                "response_time_ms": 10
            },
        )

        self.conversation.reply.return_value = response

        result = self.brain.think("hello")

        self.assertEqual(
            result.text,
            "Hello!",
        )

        self.conversation.reply.assert_called_once()

    def test_executes_adapter_tool_call_dictionary(self):
        self.calculator.execute.return_value = {"result": 4}
        self.conversation.reply.return_value = AIResponse(
            text="",
            tool_calls=[
                {"function": {"name": "calculator", "arguments": {"expression": "2+2"}}}
            ],
            metadata={"response_time_ms": 10},
        )

        self.brain.think("2+2")

        self.calculator.execute.assert_called_once_with({"expression": "2+2"})

    def test_router_failure_falls_back_to_conversation(self):
        secret = "private-router-error"
        self.tool_router.select.side_effect = RuntimeError(
            secret
        )
        self.conversation.reply.return_value = AIResponse(
            text="Hello!",
            metadata={"response_time_ms": 10},
        )

        with self.assertLogs("src.brain", level="WARNING") as captured:
            result = self.brain.think("hello")

        self.assertEqual(result.text, "Hello!")
        self.conversation.reply.assert_called_once()
        output = " ".join(captured.output)
        self.assertIn("route=none", output)
        self.assertIn("reason=RuntimeError", output)
        self.assertNotIn(secret, output)

    def test_text_mode_invalid_route_falls_back_to_conversation(self):
        adapter = Mock()
        adapter.generate.return_value = AIResponse(text="weather\n", metadata={})
        self.brain.tool_router = ToolRouter(model_name="test", adapter=adapter, route_mode="text")
        self.conversation.reply.return_value = AIResponse(text="I can help with that.", metadata={})

        result = self.brain.think("weather")

        self.assertEqual(result.text, "I can help with that.")
        adapter.generate.assert_called_once()
        self.assertNotIn("tools", adapter.generate.call_args.kwargs)
        self.conversation.reply.assert_called_once()

    def test_fast_router_executes_tool_without_conversation(self):
        self.tool_router.select.return_value = {
            "route": "calculator",
            "latency_ms": 1,
            "metadata": {},
        }
        self.calculator.execute.return_value = {"result": 4}

        result = self.brain.think("2+2")

        self.assertEqual(result.text, "4")
        self.calculator.execute.assert_called_once_with({"expression": "2+2"})
        self.conversation.reply.assert_not_called()

    def test_router_dispatches_mail_directly_with_router_arguments(self):
        self.tool_registry.get.return_value = self.mail
        self.tool_router.select.return_value = {
            "route": "apple_mail_search",
            "arguments": {"query": "invoice", "max_results": 3},
            "latency_ms": 1,
            "metadata": {},
        }
        self.mail.execute.return_value = {"summary": "One matching email."}

        result = self.brain.think("Find invoice in Mail")

        self.assertEqual(result.text, "One matching email.")
        self.mail.execute.assert_called_once_with({"query": "invoice"})
        self.conversation.reply.assert_not_called()

    # =========================================================
    # Incomplete calculations
    # =========================================================

    def test_incomplete_multiplication(self):
        result = self.brain.think("124 times")

        self.assertEqual(
            result.text,
            "What would you like to multiply 124 by?",
        )

        self.assertTrue(
            self.brain.context.has()
        )

        self.assertEqual(
            self.brain.context.get_type(),
            "calculator",
        )

        self.assertEqual(
            self.brain.context.get_data(),
            {
                "left": 124,
                "operator": "*",
            },
        )

        self.conversation.reply.assert_not_called()

    def test_incomplete_multiplication_phrase(self):
        result = self.brain.think(
            "124 multiplied by"
        )

        self.assertEqual(
            result.text,
            "What would you like to multiply 124 by?",
        )

        self.assertEqual(
            self.brain.context.get_type(),
            "calculator",
        )

        self.assertEqual(
            self.brain.context.get_data(),
            {
                "left": 124,
                "operator": "*",
            },
        )

    def test_incomplete_division(self):
        result = self.brain.think(
            "124 divided by"
        )

        self.assertEqual(
            result.text,
            "What would you like to divide 124 by?",
        )

        self.assertEqual(
            self.brain.context.get_type(),
            "calculator",
        )

        self.assertEqual(
            self.brain.context.get_data(),
            {
                "left": 124,
                "operator": "/",
            },
        )

    def test_incomplete_addition(self):
        result = self.brain.think("124 plus")

        self.assertEqual(
            result.text,
            "What would you like to add to 124?",
        )

        self.assertEqual(
            self.brain.context.get_type(),
            "calculator",
        )

        self.assertEqual(
            self.brain.context.get_data(),
            {
                "left": 124,
                "operator": "+",
            },
        )

    def test_incomplete_subtraction(self):
        result = self.brain.think("124 minus")

        self.assertEqual(
            result.text,
            "What would you like to subtract from 124?",
        )

        self.assertEqual(
            self.brain.context.get_type(),
            "calculator",
        )

        self.assertEqual(
            self.brain.context.get_data(),
            {
                "left": 124,
                "operator": "-",
            },
        )

    # =========================================================
    # Symbolic calculations
    # =========================================================

    def test_incomplete_symbolic_multiplication(self):
        result = self.brain.think("124 *")

        self.assertEqual(
            result.text,
            "What would you like to multiply 124 by?",
        )

        self.assertEqual(
            self.brain.context.get_data(),
            {
                "left": 124,
                "operator": "*",
            },
        )

    def test_incomplete_symbolic_division(self):
        result = self.brain.think("124 /")

        self.assertEqual(
            result.text,
            "What would you like to divide 124 by?",
        )

        self.assertEqual(
            self.brain.context.get_data(),
            {
                "left": 124,
                "operator": "/",
            },
        )

    def test_incomplete_symbolic_addition(self):
        result = self.brain.think("124 +")

        self.assertEqual(
            result.text,
            "What would you like to add to 124?",
        )

        self.assertEqual(
            self.brain.context.get_data(),
            {
                "left": 124,
                "operator": "+",
            },
        )

    def test_incomplete_symbolic_subtraction(self):
        result = self.brain.think("124 -")

        self.assertEqual(
            result.text,
            "What would you like to subtract from 124?",
        )

        self.assertEqual(
            self.brain.context.get_data(),
            {
                "left": 124,
                "operator": "-",
            },
        )

    # =========================================================
    # Multi-turn calculator
    # =========================================================

    def test_multi_turn_multiplication(self):
        self.calculator.execute.return_value = {
            "result": 4464
        }

        self.brain.think("124 times")

        result = self.brain.think("36")

        self.assertEqual(
            result.text,
            "4464",
        )

        self.calculator.execute.assert_called_once_with({
            "expression": "124*36"
        })

        self.assertFalse(
            self.brain.context.has()
        )

    def test_multi_turn_symbolic_multiplication(self):
        self.calculator.execute.return_value = {
            "result": 4464
        }

        self.brain.think("124 *")

        result = self.brain.think("36")

        self.assertEqual(
            result.text,
            "4464",
        )

        self.calculator.execute.assert_called_once_with({
            "expression": "124*36"
        })

        self.assertFalse(
            self.brain.context.has()
        )

    def test_multi_turn_division(self):
        self.calculator.execute.return_value = {
            "result": 31
        }

        self.brain.think("124 divided by")

        result = self.brain.think("4")

        self.assertEqual(
            result.text,
            "31",
        )

        self.calculator.execute.assert_called_once_with({
            "expression": "124/4"
        })

        self.assertFalse(
            self.brain.context.has()
        )

    def test_multi_turn_symbolic_division(self):
        self.calculator.execute.return_value = {
            "result": 31
        }

        self.brain.think("124 /")

        result = self.brain.think("4")

        self.assertEqual(
            result.text,
            "31",
        )

        self.calculator.execute.assert_called_once_with({
            "expression": "124/4"
        })

        self.assertFalse(
            self.brain.context.has()
        )

    def test_multi_turn_addition(self):
        self.calculator.execute.return_value = {
            "result": 174
        }

        self.brain.think("124 plus")

        result = self.brain.think("50")

        self.assertEqual(
            result.text,
            "174",
        )

        self.calculator.execute.assert_called_once_with({
            "expression": "124+50"
        })

        self.assertFalse(
            self.brain.context.has()
        )

    def test_multi_turn_symbolic_addition(self):
        self.calculator.execute.return_value = {
            "result": 174
        }

        self.brain.think("124 +")

        result = self.brain.think("50")

        self.assertEqual(
            result.text,
            "174",
        )

        self.calculator.execute.assert_called_once_with({
            "expression": "124+50"
        })

        self.assertFalse(
            self.brain.context.has()
        )

    def test_multi_turn_subtraction(self):
        self.calculator.execute.return_value = {
            "result": 104
        }

        self.brain.think("124 minus")

        result = self.brain.think("20")

        self.assertEqual(
            result.text,
            "104",
        )

        self.calculator.execute.assert_called_once_with({
            "expression": "124-20"
        })

        self.assertFalse(
            self.brain.context.has()
        )

    def test_multi_turn_symbolic_subtraction(self):
        self.calculator.execute.return_value = {
            "result": 104
        }

        self.brain.think("124 -")

        result = self.brain.think("20")

        self.assertEqual(
            result.text,
            "104",
        )

        self.calculator.execute.assert_called_once_with({
            "expression": "124-20"
        })

        self.assertFalse(
            self.brain.context.has()
        )

    def test_pending_calculation_handles_decimal(self):
        self.calculator.execute.return_value = {
            "result": 12.5
        }

        self.brain.think("10 plus")

        result = self.brain.think("2.5")

        self.assertEqual(
            result.text,
            "12.5",
        )

        self.calculator.execute.assert_called_once_with({
            "expression": "10+2.5"
        })

        self.assertFalse(
            self.brain.context.has()
        )

    def test_non_numeric_follow_up_keeps_pending_state(self):
        self.brain.think("124 times")

        response = AIResponse(
            text="Hello!",
            metadata={
                "response_time_ms": 10
            },
        )

        self.conversation.reply.return_value = response

        result = self.brain.think("hello")

        self.assertEqual(
            result.text,
            "Hello!",
        )

        self.assertFalse(
            self.brain.context.has()
        )

    def test_complete_calculation_goes_to_conversation(self):
        response = AIResponse(
            text="4464",
            tool_calls=[],
            metadata={
                "response_time_ms": 10
            },
        )

        self.conversation.reply.return_value = response

        result = self.brain.think(
            "124 times 36"
        )

        self.assertEqual(
            result.text,
            "4464",
        )

        self.conversation.reply.assert_called_once()

    # =========================================================
    # Calculator context isolation
    # =========================================================

    def test_calculator_context_is_saved(self):
        self.brain.think("124 times")

        self.assertTrue(
            self.brain.context.has()
        )

        self.assertEqual(
            self.brain.context.get_type(),
            "calculator",
        )

        self.assertEqual(
            self.brain.context.get_data(),
            {
                "left": 124,
                "operator": "*",
            },
        )

    def test_calculator_context_is_consumed(self):
        self.calculator.execute.return_value = {
            "result": 4464
        }

        self.brain.think("124 times")

        self.brain.think("36")

        self.assertFalse(
            self.brain.context.has()
        )

    # =========================================================
    # Weather context
    # =========================================================

    def test_weather_context_is_saved(self):
        self.weather.execute.return_value = {
            "location": "Seattle",
            "state": "Washington",
            "temperature": 70,
            "condition": "Clear sky",
            "wind_speed": 4,
            "summary": (
                "70°F, clear sky, 4 mph winds."
            ),
        }

        tool_call = Mock()
        tool_call.function.name = "weather"
        tool_call.function.arguments = {
            "location": "Seattle",
            "temperature": 70,
        }

        response = AIResponse(
            text="70°F, clear sky, 4 mph winds.",
            tool_calls=[
                tool_call
            ],
            metadata={
                "response_time_ms": 10
            },
        )

        self.conversation.reply.return_value = response

        result = self.brain.think(
            "weather in Seattle"
        )

        self.assertEqual(
            result.text,
            "70°F, clear sky, 4 mph winds.",
        )

        self.assertTrue(
            self.brain.context.has()
        )

        self.assertEqual(
            self.brain.context.get_type(),
            "weather",
        )

        self.assertEqual(
            self.brain.context.get_data(),
            {
                "location": "Seattle",
                "temperature": 70,
            },
        )

    def test_weather_follow_up_uses_previous_location(
        self,
    ):
        self.brain.context.set(
            "weather",
            {
                "location": "Seattle"
            },
        )

        self.weather.execute.return_value = {
            "location": "Seattle",
            "state": "Washington",
            "date": "2026-08-23",
            "high": 79,
            "low": 52,
            "condition": "Foggy",
            "precipitation_probability": 1,
            "summary": (
                "79°F / 52°F, foggy, "
                "1% chance of precipitation."
            ),
        }

        result = self.brain.think(
            "What about tomorrow?"
        )

        self.assertEqual(
            result.text,
            "79°F / 52°F, foggy, "
            "1% chance of precipitation.",
        )

        self.weather.execute.assert_called_once_with({
            "location": "Seattle",
            "date": "tomorrow",
        })

        self.assertFalse(
            self.brain.context.has()
        )

        self.conversation.reply.assert_not_called()

    def test_weather_follow_up_how_about_tomorrow(
        self,
    ):
        self.brain.context.set(
            "weather",
            {
                "location": "Seattle"
            },
        )

        self.weather.execute.return_value = {
            "location": "Seattle",
            "state": "Washington",
            "date": "2026-08-23",
            "high": 79,
            "low": 52,
            "condition": "Foggy",
            "precipitation_probability": 1,
            "summary": (
                "79°F / 52°F, foggy, "
                "1% chance of precipitation."
            ),
        }

        result = self.brain.think(
            "How about tomorrow?"
        )

        self.assertEqual(
            result.text,
            "79°F / 52°F, foggy, "
            "1% chance of precipitation.",
        )

        self.weather.execute.assert_called_once_with({
            "location": "Seattle",
            "date": "tomorrow",
        })

        self.assertFalse(
            self.brain.context.has()
        )

    def test_weather_follow_up_without_context_uses_llm(
        self,
    ):
        response = AIResponse(
            text="Please specify a location.",
            metadata={
                "response_time_ms": 10
            },
        )

        self.conversation.reply.return_value = response

        result = self.brain.think(
            "What about tomorrow?"
        )

        self.assertEqual(
            result.text,
            "Please specify a location.",
        )

        self.conversation.reply.assert_called_once()

    def test_unrelated_request_clears_weather_context(
        self,
    ):
        self.brain.context.set(
            "weather",
            {
                "location": "Seattle"
            },
        )

        response = AIResponse(
            text="The capital of Tennessee is Nashville.",
            metadata={
                "response_time_ms": 10
            },
        )

        self.conversation.reply.return_value = response

        result = self.brain.think(
            "capital of Tennessee"
        )

        self.assertEqual(
            result.text,
            "The capital of Tennessee is Nashville.",
        )

        self.assertFalse(
            self.brain.context.has()
        )

    def test_tomorrow_after_unrelated_request_does_not_use_old_weather_context(
        self,
    ):
        self.brain.context.set(
            "weather",
            {
                "location": "Seattle"
            },
        )

        first_response = AIResponse(
            text="The capital of Tennessee is Nashville.",
            metadata={
                "response_time_ms": 10
            },
        )

        second_response = AIResponse(
            text="Please specify a location.",
            metadata={
                "response_time_ms": 10
            },
        )

        self.conversation.reply.side_effect = [
            first_response,
            second_response,
        ]

        self.brain.think(
            "capital of Tennessee"
        )

        self.assertFalse(
            self.brain.context.has()
        )

        result = self.brain.think(
            "tomorrow?"
        )

        self.assertEqual(
            result.text,
            "Please specify a location.",
        )

        self.weather.execute.assert_not_called()

        self.assertEqual(
            self.conversation.reply.call_count,
            2,
        )

    def test_weather_context_is_consumed_after_follow_up(
        self,
    ):
        self.brain.context.set(
            "weather",
            {
                "location": "Seattle"
            },
        )

        self.weather.execute.return_value = {
            "location": "Seattle",
            "state": "Washington",
            "date": "2026-08-23",
            "high": 79,
            "low": 52,
            "condition": "Foggy",
            "precipitation_probability": 1,
            "summary": (
                "79°F / 52°F, foggy, "
                "1% chance of precipitation."
            ),
        }

        result = self.brain.think(
            "tomorrow"
        )

        self.assertEqual(
            result.text,
            "79°F / 52°F, foggy, "
            "1% chance of precipitation.",
        )

        self.weather.execute.assert_called_once_with({
            "location": "Seattle",
            "date": "tomorrow",
        })

        self.assertFalse(
            self.brain.context.has()
        )

    # =========================================================
    # Memory
    # =========================================================

    def test_memory_confirmation(self):
        self.memory_manager.has_pending.return_value = True

        result = self.brain.think("yes")

        self.memory_manager.confirm.assert_called_once()

        self.assertEqual(
            result.text,
            "Got it, Sir. I'll remember that.",
        )

    def test_memory_rejection(self):
        self.memory_manager.has_pending.return_value = True

        result = self.brain.think("no")

        self.memory_manager.reject.assert_called_once()

        self.assertEqual(
            result.text,
            "Understood, Sir. I won't save it.",
        )

    def test_memory_context_is_retrieved(self):
        self.memory_retriever.retrieve.return_value = [
            {
                "text": (
                    "I prefer Indian food "
                    "when traveling"
                )
            }
        ]

        response = AIResponse(
            text="I'd recommend Indian food.",
            metadata={
                "response_time_ms": 10
            },
        )

        self.conversation.reply.return_value = response

        result = self.brain.think(
            "What food should I try?"
        )

        self.assertEqual(
            result.text,
            "I'd recommend Indian food.",
        )

        self.conversation.reply.assert_called_once()

        args, kwargs = (
            self.conversation.reply.call_args
        )

        self.assertEqual(
            args[0],
            "What food should I try?",
        )

        self.assertIsNotNone(
            kwargs.get("context")
        )

        self.assertIn(
            "I prefer Indian food when traveling",
            kwargs["context"],
        )

    def test_no_memory_context_when_no_matches(
        self,
    ):
        self.memory_retriever.retrieve.return_value = []

        response = AIResponse(
            text="Hello!",
            metadata={
                "response_time_ms": 10
            },
        )

        self.conversation.reply.return_value = response

        self.brain.think("hello")

        args, kwargs = (
            self.conversation.reply.call_args
        )

        self.assertEqual(
            args[0],
            "hello",
        )

        self.assertIsNone(
            kwargs.get("context")
        )

    def test_existing_context_expires_after_unrelated_turn(
        self,
    ):
        self.brain.context.set(
            "weather",
            {
                "location": "Seattle",
            },
            turns=1,
        )

        response = AIResponse(
            text="The capital of Tennessee is Nashville.",
            metadata={
                "response_time_ms": 10,
            },
        )

        self.conversation.reply.return_value = response

        result = self.brain.think(
            "What is the capital of Tennessee?"
        )

        self.assertEqual(
            result.text,
            "The capital of Tennessee is Nashville.",
        )

        self.assertFalse(
            self.brain.context.has()
        )

    def test_new_context_is_not_expired_immediately(
        self,
    ):
        self.weather.execute.return_value = {
            "location": "Seattle",
            "state": "Washington",
            "temperature": 70,
            "condition": "Clear sky",
            "wind_speed": 4,
            "summary": (
                "70°F, clear sky, 4 mph winds."
            ),
        }

        tool_call = Mock()
        tool_call.function.name = "weather"
        tool_call.function.arguments = {
            "location": "Seattle",
        }

        response = AIResponse(
            text="70°F, clear sky, 4 mph winds.",
            tool_calls=[
                tool_call,
            ],
            metadata={
                "response_time_ms": 10,
            },
        )

        self.conversation.reply.return_value = response

        result = self.brain.think(
            "What's the weather in Seattle?"
        )

        self.assertEqual(
            result.text,
            "70°F, clear sky, 4 mph winds.",
        )

        self.assertTrue(
            self.brain.context.has()
        )

        self.assertEqual(
            self.brain.context.get_type(),
            "weather",
        )

        self.assertEqual(
            self.brain.context.get_data(),
            {
                "location": "Seattle",
                "temperature": 70,
            },
        )

    def test_consumed_context_is_not_advanced(
        self,
    ):
        self.brain.context.set(
            "weather",
            {
                "location": "Seattle",
            },
            turns=1,
        )

        self.weather.execute.return_value = {
            "location": "Seattle",
            "state": "Washington",
            "date": "2026-08-25",
            "high": 79,
            "low": 52,
            "condition": "Foggy",
            "precipitation_probability": 1,
            "summary": (
                "79°F / 52°F, foggy, "
                "1% chance of precipitation."
            ),
        }

        result = self.brain.think(
            "tomorrow"
        )

        self.assertEqual(
            result.text,
            "79°F / 52°F, foggy, "
            "1% chance of precipitation.",
        )

        self.assertFalse(
            self.brain.context.has()
        )

    def test_replacing_context_gets_fresh_lifetime(
        self,
    ):
        self.brain.context.set(
            "weather",
            {
                "location": "Seattle",
            },
            turns=1,
        )

        # Simulate a new weather request replacing the
        # existing context.
        self.brain.context.set(
            "weather",
            {
                "location": "Portland",
            },
            turns=1,
        )

        self.assertTrue(
            self.brain.context.has()
        )

        self.assertEqual(
            self.brain.context.get_data(),
            {
                "location": "Portland",
            },
        )

    def test_weather_follow_up_with_new_location(self):
        self.brain.context.set(
            "weather",
            {
                "location": "Seattle",
            },
            turns=1,
        )

        resolver_result = {
            "is_follow_up": True,
            "intent": "weather_current",
            "relative_date": None,
            "location": "Portland",
        }

        self.brain.follow_up_resolver.resolve = Mock(
            return_value=resolver_result
        )

        self.weather.execute.return_value = {
            "location": "Portland",
            "state": "Oregon",
            "temperature": 68,
            "condition": "Clear sky",
            "wind_speed": 5,
            "summary": "68°F, clear sky, 5 mph winds.",
        }

        result = self.brain.think(
            "What about Portland?"
        )

        self.assertEqual(
            result.text,
            "68°F, clear sky, 5 mph winds.",
        )

        self.weather.execute.assert_called_once_with({
            "location": "Portland",
        })

        self.assertFalse(
            self.brain.context.has()
        )

    def test_weather_follow_up_uses_context_location(
        self,
    ):
        self.brain.context.set(
            "weather",
            {
                "location": "Seattle",
            },
            turns=1,
        )

        resolver_result = {
            "is_follow_up": True,
            "intent": "weather_current",
            "relative_date": None,
            "location": None,
        }

        self.brain.follow_up_resolver.resolve = Mock(
            return_value=resolver_result
        )

        self.weather.execute.return_value = {
            "location": "Seattle",
            "state": "Washington",
            "temperature": 70,
            "condition": "Clear sky",
            "wind_speed": 4,
            "summary": "70°F, clear sky, 4 mph winds.",
        }

        result = self.brain.think(
            "What about there?"
        )

        self.assertEqual(
            result.text,
            "70°F, clear sky, 4 mph winds.",
        )

        self.weather.execute.assert_called_once_with({
            "location": "Seattle",
        })

        self.assertFalse(
            self.brain.context.has()
        )

    def test_weather_follow_up_uses_context_location_for_tomorrow(
        self,
    ):
        self.brain.context.set(
            "weather",
            {
                "location": "Seattle",
            },
            turns=1,
        )

        resolver_result = {
            "is_follow_up": True,
            "intent": "weather_forecast",
            "relative_date": "tomorrow",
            "location": None,
        }

        self.brain.follow_up_resolver.resolve = Mock(
            return_value=resolver_result
        )

        self.weather.execute.return_value = {
            "location": "Seattle",
            "state": "Washington",
            "date": "tomorrow",
            "high": 79,
            "low": 52,
            "condition": "Foggy",
            "precipitation_probability": 1,
        }

        result = self.brain.think(
            "How about there tomorrow?"
        )

        self.assertEqual(
            result.text,
            "79°F / 52°F, foggy, 1% chance of precipitation.",
        )

        self.weather.execute.assert_called_once_with({
            "location": "Seattle",
            "date": "tomorrow",
        })

        self.assertFalse(
            self.brain.context.has()
        )

    def test_calculator_result_context_is_saved(self):
        self.brain.context.set(
            "calculator",
            {
                "result": 4464,
            },
            turns=1,
        )

        context = self.brain.context.get()

        self.assertEqual(
            context,
            {
                "type": "calculator",
                "data": {
                    "result": 4464,
                },
            },
        )

    def test_calculator_result_context_is_consumed(self):
        self.brain.context.set(
            "calculator",
            {
                "result": 4464,
            },
            turns=1,
        )

        context = self.brain.context.consume()

        self.assertEqual(
            context,
            {
                "type": "calculator",
                "data": {
                    "result": 4464,
                },
            },
        )

        self.assertFalse(
            self.brain.context.has()
        )

    def test_calculator_follow_up_divides_result(self):
        self.brain.context.set(
            "calculator",
            {
                "result": 4464,
            },
            turns=1,
        )

        self.calculator.execute.return_value = {
            "result": 1116,
        }

        result = self.brain.think(
            "Divide that by 4"
        )

        self.assertEqual(
            result.text,
            "1116",
        )

        self.calculator.execute.assert_called_once_with({
            "expression": "4464/4",
        })

    def test_calculator_follow_up_adds_to_result(self):
        self.brain.context.set(
            "calculator",
            {
                "result": 4464,
            },
            turns=1,
        )

        self.calculator.execute.return_value = {
            "result": 4564,
        }

        result = self.brain.think(
            "Add 100"
        )

        self.assertEqual(
            result.text,
            "4564",
        )

        self.calculator.execute.assert_called_once_with({
            "expression": "4464+100",
        })

    def test_calculator_follow_up_multiplies_result(self):
        self.brain.context.set(
            "calculator",
            {
                "result": 4464,
            },
            turns=1,
        )

        self.calculator.execute.return_value = {
            "result": 8928,
        }

        result = self.brain.think(
            "Multiply that by 2"
        )

        self.assertEqual(
            result.text,
            "8928",
        )

        self.calculator.execute.assert_called_once_with({
            "expression": "4464*2",
        })

    def test_calculator_follow_up_subtracts_from_result(self):
        self.brain.context.set(
            "calculator",
            {
                "result": 4464,
            },
            turns=1,
        )

        self.calculator.execute.return_value = {
            "result": 4364,
        }

        result = self.brain.think(
            "Subtract 100"
        )

        self.assertEqual(
            result.text,
            "4364",
        )

        self.calculator.execute.assert_called_once_with({
            "expression": "4464-100",
        })

    def test_calculator_follow_up_uses_that(self):
        self.brain.context.set(
            "calculator",
            {
                "result": 4464,
            },
            turns=1,
        )

        self.calculator.execute.return_value = {
            "result": 1116,
        }

        result = self.brain.think(
            "What is that divided by 4?"
        )

        self.assertEqual(
            result.text,
            "1116",
        )

        self.calculator.execute.assert_called_once_with({
            "expression": "4464/4",
        })

    def test_calculator_follow_up_supports_symbolic_operators(self):
        cases = [
            ("+500", "4464+500", 4964),
            ("-10", "4464-10", 4454),
            ("*2", "4464*2", 8928),
            ("/4", "4464/4", 1116),
        ]

        for message, expression, value in cases:
            with self.subTest(message=message):
                self.brain.context.set(
                    "calculator",
                    {"result": 4464},
                    turns=1,
                )
                self.calculator.execute.reset_mock()
                self.calculator.execute.return_value = {
                    "result": value,
                }

                result = self.brain.think(message)

                self.assertEqual(result.text, str(value))
                self.calculator.execute.assert_called_once_with({
                    "expression": expression,
                })
                self.conversation.reply.assert_not_called()

    def test_calculator_result_context_expires(self):
        self.brain.context.set(
            "calculator",
            {
                "result": 4464,
            },
            turns=1,
        )

        self.brain.context.advance_turn()

        self.assertFalse(
            self.brain.context.has()
        )

    def test_unrelated_request_clears_calculator_result_context(
        self,
    ):
        self.brain.context.set(
            "calculator",
            {
                "result": 4464,
            },
            turns=1,
        )

        self.conversation.reply.return_value = AIResponse(
            text="The capital of Tennessee is Nashville.",
            metadata={
                "response_time_ms": 10,
            },
        )

        result = self.brain.think(
            "What is the capital of Tennessee?"
        )

        self.assertEqual(
            result.text,
            "The capital of Tennessee is Nashville.",
        )

        self.assertFalse(
            self.brain.context.has()
        )
    
if __name__ == "__main__":
    unittest.main()
