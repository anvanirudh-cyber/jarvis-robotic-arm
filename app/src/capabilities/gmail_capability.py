class GmailCapability:
    tool_name = "gmail_search"
    def handles_tool(self, name):
        return name == self.tool_name
    def handle_message(self, message, context, tool_executor):
        return None
    def handle_tool_result(self, arguments, result, context):
        context.clear()
    @staticmethod
    def format_result(result):
        return result.get("error") or result.get("summary", "Gmail search completed.")
