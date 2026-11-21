import unittest

from src.capabilities.capability_registry import CapabilityRegistry
from src.context.conversation_context import ConversationContext


class FakeCapability:

    def __init__(self):
        self.tool_results = []

    def handles_tool(self, tool_name):
        return tool_name == "example"

    def handle_message(self, message, context, tool_executor):
        if message == "follow up":
            return "handled"
        return None

    def handle_tool_result(self, arguments, result, context):
        self.tool_results.append((arguments, result))

    def format_result(self, result):
        return result["text"]


class TestCapabilityRegistry(unittest.TestCase):

    def test_delegates_follow_up_result_handling_and_formatting(self):
        capability = FakeCapability()
        registry = CapabilityRegistry([capability])
        context = ConversationContext()

        self.assertEqual(
            registry.handle_message("follow up", context, object()),
            "handled",
        )

        registry.handle_tool_result(
            "example",
            {"value": 1},
            {"text": "done"},
            context,
        )

        self.assertEqual(
            capability.tool_results,
            [({"value": 1}, {"text": "done"})],
        )
        self.assertEqual(
            registry.format_result("example", {"text": "done"}),
            "done",
        )

    def test_context_keeps_independent_active_state_types(self):
        context = ConversationContext()
        context.set("calculator", {"result": 10}, turns=1)
        context.set("weather", {"location": "Seattle"}, turns=2)

        self.assertEqual(context.get_data("calculator"), {"result": 10})
        self.assertEqual(context.get_data("weather"), {"location": "Seattle"})

        context.advance_turn("calculator")

        self.assertFalse(context.has("calculator"))
        self.assertTrue(context.has("weather"))
