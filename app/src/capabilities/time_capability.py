class TimeCapability:

    tool_name = "time"

    def handles_tool(self, tool_name):
        return tool_name == self.tool_name

    def handle_message(self, message, context, tool_executor):
        return None

    def handle_tool_result(self, arguments, result, context):
        context.clear()

    @staticmethod
    def format_result(result):
        return str(result["time"]) if "time" in result else None
