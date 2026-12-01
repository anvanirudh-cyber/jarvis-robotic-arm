import unittest

from src.ai.ai_engine import AIEngine
from src.personality import PERSONALITY
from src.runtime import build_brain


class FakeAdapter:

    def __init__(self):
        self.calls = []

    def generate(self, messages, tools, **kwargs):
        self.calls.append({
            "messages": messages,
            "tools": tools,
            **kwargs,
        })
        return "response"


class TestAIEngine(unittest.TestCase):

    def test_adds_personality_as_main_system_message(self):
        adapter = FakeAdapter()
        engine = AIEngine(adapter, PERSONALITY)
        messages = [{"role": "user", "content": "Hello"}]
        tools = [{"type": "function"}]

        response = engine.generate(messages, tools)

        self.assertEqual(response, "response")
        self.assertEqual(adapter.calls[0]["messages"], [
            {"role": "system", "content": PERSONALITY},
            {"role": "user", "content": "Hello"},
        ])
        self.assertEqual(adapter.calls[0]["tools"], tools)

    def test_terminal_imports_the_shared_builder(self):
        from src import main as terminal_main

        self.assertIs(terminal_main.build_brain, build_brain)
