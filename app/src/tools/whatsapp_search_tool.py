from src.integrations.whatsapp_accessibility import (
    WhatsAppAccessibilityError,
    inspect_whatsapp,
)


class WhatsAppSearchTool:
    def definition(self):
        return {
            "type": "function",
            "function": {
                "name": "whatsapp_search",
                "description": (
                    "Read-only inspection of WhatsApp Accessibility controls, conversation names, and matching visible messages. "
                    "With no arguments, lists safely identified search controls and conversation names. "
                    "For message retrieval, provide the exact name of the already-open conversation and a search term. "
                    "Returns only matching visible messages; does not open chats or search message history."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "conversation": {"type": "string", "description": "Exact name of the already-open conversation."},
                        "query": {"type": "string", "description": "Text that matching visible messages must contain."},
                        "max_results": {"type": "integer", "description": "Maximum matching messages to return, from 1 to 10."},
                    },
                },
            },
        }

    def execute(self, arguments):
        conversation = arguments.get("conversation", "")
        query = arguments.get("query", "")
        if bool(conversation) != bool(query):
            return {"error": "Provide both an exact conversation name and search text, or omit both to inspect WhatsApp."}
        if conversation and (not isinstance(conversation, str) or not conversation.strip()):
            return {"error": "Provide the exact WhatsApp conversation name."}
        if len(conversation) > 160:
            return {"error": "WhatsApp conversation name must be 160 characters or fewer."}
        if query and (not isinstance(query, str) or not query.strip()):
            return {"error": "Provide text to search for in the visible WhatsApp messages."}
        if query and len(query) > 256:
            return {"error": "WhatsApp search text must be 256 characters or fewer."}

        limit = arguments.get("max_results", 5)
        if isinstance(limit, bool) or not isinstance(limit, int):
            limit = 5
        limit = max(1, min(10, limit))

        try:
            found = inspect_whatsapp(
                query=query.strip() or None,
                conversation=conversation.strip() or None,
                limit=limit,
            )
        except WhatsAppAccessibilityError as exc:
            return {"error": str(exc)}

        messages = found["messages"]
        if not query:
            return {
                "summary": "WhatsApp accessibility inspection completed.",
                "search_controls": found["search_controls"],
                "conversation_names": found["conversation_names"],
                "messages": [],
            }
        if conversation.strip().casefold() not in {
            name.casefold() for name in found["conversation_names"]
        }:
            return {"error": "Open the exact conversation in WhatsApp and retry. No message text was read."}
        if not messages:
            return {"summary": "No matching visible messages.", "messages": []}
        return {
            "summary": "\n".join(messages),
            "messages": messages,
        }
