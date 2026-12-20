class AppleAppsCapability:
    tool_names = {
        "apple_mail_search",
        "apple_notes_search",
        "apple_messages_search",
        "whatsapp_search",
        "whatsapp_database_search",
    }

    def handles_tool(self, tool_name):
        return tool_name in self.tool_names

    def handle_message(self, message, context, tool_executor):
        return None

    def handle_tool_result(self, arguments, result, context):
        context.clear()

    @staticmethod
    def format_result(result):
        return result.get("error") or result.get("summary", "Apple app search completed.")
