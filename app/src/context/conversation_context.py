class ConversationContext:

    def __init__(self):
        self._contexts = {}
        self._active_type = None

    def set(self, context_type, data, turns=1):
        context = {
            "type": context_type,
            "data": data,
        }
        self._contexts[context_type] = {
            "context": context,
            "turns_remaining": turns,
        }
        self._active_type = context_type

    def get(self, context_type=None):
        context_type = context_type or self._active_type

        if not self.has(context_type):
            return None

        return self._contexts[context_type]["context"]

    def get_type(self, context_type=None):
        context = self.get(context_type)

        if context is None:
            return None

        return context["type"]

    def get_data(self, context_type=None):
        context = self.get(context_type)

        if context is None:
            return None

        return context["data"]

    def has(self, context_type=None):
        if context_type is None:
            return any(
                entry["turns_remaining"] > 0
                for entry in self._contexts.values()
            )

        entry = self._contexts.get(context_type)

        return (
            entry is not None
            and entry["turns_remaining"] > 0
        )

    def clear(self, context_type=None):
        if context_type is None:
            self._contexts.clear()
            self._active_type = None
            return

        self._contexts.pop(context_type, None)

        if self._active_type == context_type:
            self._active_type = next(
                reversed(self._contexts),
                None,
            )

    def consume(self, context_type=None):
        context = self.get(context_type)

        if context is None:
            return None

        self.clear(context["type"])

        return context

    def advance_turn(self, context_type=None):
        if context_type is None:
            for active_type in list(self._contexts):
                self.advance_turn(active_type)
            return

        entry = self._contexts.get(context_type)

        if entry is None:
            return

        entry["turns_remaining"] -= 1

        if entry["turns_remaining"] <= 0:
            self.clear(context_type)

    def snapshot(self):
        return {
            context_type: entry["context"]
            for context_type, entry in self._contexts.items()
            if entry["turns_remaining"] > 0
        }

    def advance_unchanged(self, snapshot):
        for context_type, context in snapshot.items():
            if self.get(context_type) is context:
                self.advance_turn(context_type)
