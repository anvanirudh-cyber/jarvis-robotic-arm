class CapabilityRegistry:
    """Dispatch capability-owned state, formatting, and follow-up behavior."""

    def __init__(self, capabilities):
        self.capabilities = list(capabilities)

    def handle_message(self, message, context, tool_executor):
        for capability in self.capabilities:
            response = capability.handle_message(
                message,
                context,
                tool_executor,
            )

            if response is not None:
                return response

        return None

    def handle_tool_result(self, tool_name, arguments, result, context):
        for capability in self.capabilities:
            if capability.handles_tool(tool_name):
                capability.handle_tool_result(
                    arguments,
                    result,
                    context,
                )
                return

        context.clear()

    def format_result(self, tool_name, result):
        for capability in self.capabilities:
            if capability.handles_tool(tool_name):
                return capability.format_result(result)

        return None
