from src.integrations.whatsapp_sqlite_search import (
    WhatsAppDatabaseSearchError,
    WhatsAppSQLiteSearch,
)


class WhatsAppDatabaseSearchTool:
    def __init__(self, searcher=None):
        self.searcher = searcher or WhatsAppSQLiteSearch()

    def definition(self):
        return {
            "type": "function",
            "function": {
                "name": "whatsapp_database_search",
                "description": (
                    "Read-only search of local WhatsApp Desktop chat history. "
                    "Use contact, keyword, or inclusive YYYY-MM-DD date filters. "
                    "Search is limited to the newest 2,000 matching chat/date candidates and returns at most 10 messages."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "contact": {"type": "string", "description": "Partial contact name, phone, or WhatsApp ID."},
                        "keyword": {"type": "string", "description": "Case-insensitive text to find in message bodies."},
                        "start_date": {"type": "string", "description": "Inclusive start date in YYYY-MM-DD format."},
                        "end_date": {"type": "string", "description": "Inclusive end date in YYYY-MM-DD format."},
                        "max_results": {"type": "integer", "description": "Maximum messages to return, from 1 to 10."},
                    },
                },
            },
        }

    def execute(self, arguments):
        try:
            found = self.searcher.search(
                contact=arguments.get("contact"),
                query=arguments.get("keyword"),
                start_date=arguments.get("start_date"),
                end_date=arguments.get("end_date"),
                limit=arguments.get("max_results", 5),
            )
        except ValueError as exc:
            return {"error": str(exc)}
        except WhatsAppDatabaseSearchError as exc:
            return {"error": str(exc)}

        messages = found["messages"]
        if not messages:
            summary = "No WhatsApp messages matched those filters."
        else:
            summary = "\n".join(
                f"{item['date'] or 'Unknown date'} | {item['chat']} | {item['sender']}: {item['text']}"
                for item in messages
            )
        result = {
            "summary": summary,
            "messages": messages,
            "scanned": found["scanned"],
            "scan_limit_reached": found["scan_limit_reached"],
        }
        if found["scan_limit_reached"]:
            result["notice"] = "Search scan limit reached. Add a contact or date filter to narrow the search."
        return result
