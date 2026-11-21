class AIEngine:

    def __init__(self, adapter, system_prompt):
        self.adapter = adapter
        self.system_prompt = system_prompt

    def generate(self, messages, tools):
        prompt_messages = [
            {"role": "system", "content": self.system_prompt},
            *messages
        ]
        return self.adapter.generate(prompt_messages, tools)
