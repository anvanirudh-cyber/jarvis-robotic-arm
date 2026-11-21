import json


class ToolExecutor:
    """Execute registered tools using their existing result contract."""

    def __init__(self, tool_registry):
        self.tool_registry = tool_registry

    def execute_request(self, tool_name, arguments):
        tool = self.tool_registry.get(tool_name)

        if tool is None:
            return {
                "error": f"Unknown tool: {tool_name}"
            }

        if not isinstance(arguments, dict):
            return {
                "error": "Tool arguments must be a JSON object."
            }

        try:
            return tool.execute(arguments)
        except Exception as exc:
            return {
                "error": str(exc)
            }

    def execute_tool_call(self, tool_call):
        tool_name = tool_call.function.name
        arguments, error = self.normalize_arguments(
            tool_call.function.arguments
        )

        if error is not None:
            return error

        return self.execute_request(tool_name, arguments)

    def normalize_arguments(self, arguments):

        if isinstance(arguments, str):
            try:
                arguments = json.loads(arguments)
            except json.JSONDecodeError as exc:
                return None, {
                    "error": f"Invalid tool arguments: {exc}"
                }

        if not isinstance(arguments, dict):
            return None, {
                "error": "Tool arguments must be a JSON object."
            }

        return arguments, None
