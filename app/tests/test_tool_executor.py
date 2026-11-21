import unittest
from unittest.mock import Mock

from src.tools.tool_executor import ToolExecutor
from src.tools.tool_registry import ToolRegistry


class TestToolExecutor(unittest.TestCase):

    def setUp(self):
        self.registry = ToolRegistry()
        self.tool = Mock()
        self.registry.register("example", self.tool)
        self.executor = ToolExecutor(self.registry)

    def test_executes_registered_tool(self):
        self.tool.execute.return_value = {"result": "ok"}

        result = self.executor.execute_request(
            "example",
            {"value": 1},
        )

        self.assertEqual(result, {"result": "ok"})
        self.tool.execute.assert_called_once_with({"value": 1})

    def test_normalizes_invalid_tool_requests(self):
        self.assertEqual(
            self.executor.execute_request("missing", {}),
            {"error": "Unknown tool: missing"},
        )
        self.assertEqual(
            self.executor.execute_request("example", "{}"),
            {"error": "Tool arguments must be a JSON object."},
        )
