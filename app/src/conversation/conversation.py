class Conversation:

    def __init__(self, ai_engine, tool_registry):
        self.ai_engine = ai_engine
        self.tool_registry = tool_registry
        self.ledger = []

    def reply(self, message, context=None, think=False):
        self.ledger.append({
            "role": "user",
            "content": message
        })

        messages = list(self.ledger)

        if context:
            messages.insert(
                0,
                {
                    "role": "system",
                    "content": context,
                },
            )

        if think:
            response = self.ai_engine.generate(
                messages, self.tool_registry.definitions(), think=True
            )
        else:
            response = self.ai_engine.generate(
                messages, self.tool_registry.definitions()
            )

        assistant_message = {
            "role": "assistant",
            "content": response.text
        }

        if response.tool_calls:
            assistant_message["tool_calls"] = response.tool_calls

        self.ledger.append(assistant_message)

        return response
