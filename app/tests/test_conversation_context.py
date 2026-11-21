import unittest

from src.context.conversation_context import ConversationContext


class TestConversationContext(unittest.TestCase):

    def setUp(self):
        self.context = ConversationContext()

    def test_starts_empty(self):
        self.assertFalse(
            self.context.has()
        )

        self.assertIsNone(
            self.context.get()
        )

        self.assertIsNone(
            self.context.get_type()
        )

        self.assertIsNone(
            self.context.get_data()
        )

    def test_set_context(self):
        self.context.set(
            "weather",
            {
                "location": "Seattle",
            },
        )

        self.assertTrue(
            self.context.has()
        )

        self.assertEqual(
            self.context.get_type(),
            "weather",
        )

        self.assertEqual(
            self.context.get_data(),
            {
                "location": "Seattle",
            },
        )

    def test_get_context(self):
        expected = {
            "type": "weather",
            "data": {
                "location": "Seattle",
            },
        }

        self.context.set(
            "weather",
            {
                "location": "Seattle",
            },
        )

        self.assertEqual(
            self.context.get(),
            expected,
        )

    def test_context_can_be_replaced(self):
        self.context.set(
            "weather",
            {
                "location": "Seattle",
            },
        )

        self.context.set(
            "calculator",
            {
                "left": 124,
                "operator": "*",
            },
        )

        self.assertEqual(
            self.context.get_type(),
            "calculator",
        )

        self.assertEqual(
            self.context.get_data(),
            {
                "left": 124,
                "operator": "*",
            },
        )

    def test_clear(self):
        self.context.set(
            "weather",
            {
                "location": "Seattle",
            },
        )

        self.context.clear()

        self.assertFalse(
            self.context.has()
        )

        self.assertIsNone(
            self.context.get()
        )

        self.assertIsNone(
            self.context.get_type()
        )

        self.assertIsNone(
            self.context.get_data()
        )

    def test_consume_returns_context_and_clears_it(self):
        self.context.set(
            "calculator",
            {
                "left": 124,
                "operator": "*",
            },
        )

        consumed = self.context.consume()

        self.assertEqual(
            consumed,
            {
                "type": "calculator",
                "data": {
                    "left": 124,
                    "operator": "*",
                },
            },
        )

        self.assertFalse(
            self.context.has()
        )

        self.assertIsNone(
            self.context.get()
        )

    def test_consume_empty_context(self):
        consumed = self.context.consume()

        self.assertIsNone(
            consumed
        )

        self.assertFalse(
            self.context.has()
        )

    def test_context_expires_after_turn(self):
        self.context.set(
            "weather",
            {
                "location": "Seattle",
            },
            turns=1,
        )

        self.assertTrue(
            self.context.has()
        )

        self.context.advance_turn()

        self.assertFalse(
            self.context.has()
        )


    def test_context_survives_configured_number_of_turns(self):
        self.context.set(
            "weather",
            {
                "location": "Seattle",
            },
            turns=2,
        )

        self.context.advance_turn()

        self.assertTrue(
            self.context.has()
        )

        self.context.advance_turn()

        self.assertFalse(
            self.context.has()
        )


    def test_consume_clears_context_immediately(self):
        self.context.set(
            "weather",
            {
                "location": "Seattle",
            },
            turns=2,
        )

        context = self.context.consume()

        self.assertEqual(
            context,
            {
                "type": "weather",
                "data": {
                    "location": "Seattle",
                },
            },
        )

        self.assertFalse(
            self.context.has()
        )


if __name__ == "__main__":
    unittest.main()