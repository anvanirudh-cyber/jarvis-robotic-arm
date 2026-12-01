class AIEngine:

    def __init__(self, adapter, system_prompt):
        self.adapter = adapter
        self.system_prompt = system_prompt

    def generate(self, messages, tools, think=False):
        prompt_messages = [
            {"role": "system", "content": self.system_prompt},
            *messages
        ]
        if think:
            return self.adapter.generate(prompt_messages, tools, think=True)
        return self.adapter.generate(prompt_messages, tools)
