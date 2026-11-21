
import logging
import re


logger = logging.getLogger(__name__)


class MemoryManager:

    def __init__(self, store):
        self.store = store
        self.pending_memory = None

    def detect_candidate(self, message):
        if not isinstance(message, str):
            return None

        text = message.strip()

        if not text:
            return None

        lower = text.lower()

        if lower.startswith("remember that "):
            candidate = text[len("remember that "):].strip()

            if candidate:
                return candidate

        if lower.startswith("remember "):
            candidate = text[len("remember "):].strip()

            if candidate:
                return candidate

        patterns = [
            r"^i prefer (.+)$",
            r"^i like (.+)$",
            r"^i love (.+)$",
            r"^my favorite (.+?) is (.+)$",
            r"^i always (.+)$",
            r"^i usually (.+)$",
            r"^from now on,? (.+)$",

            # First-person facts, plans, and activities.
            # The memory judge decides whether these are
            # useful enough to propose for memory.
            r"^i am (.+)$",
            r"^i'm (.+)$",
            r"^i have (.+)$",
            r"^i had (.+)$",
            r"^i will (.+)$",
            r"^i plan to (.+)$",
            r"^i work (.+)$",
            r"^i live (.+)$",
        ]

        for pattern in patterns:
            match = re.match(
                pattern,
                text,
                re.IGNORECASE,
            )

            if match:
                return text

        return None

    def request_confirmation(self, candidate):
        self.pending_memory = candidate

        logger.info(
            "Memory candidate awaiting approval."
        )

        return (
            "Sir, would you like me to remember that: "
            f"{candidate}?"
        )

    def has_pending(self):
        return self.pending_memory is not None

    def confirm(self):
        if not self.pending_memory:
            return None

        candidate = self.pending_memory

        memory = self.store.add(candidate)

        self.pending_memory = None

        return memory

    def reject(self):
        if not self.pending_memory:
            return False

        self.pending_memory = None

        logger.info(
            "Memory candidate rejected."
        )

        return True

    def pending_text(self):
        return self.pending_memory

    def format_memories(self):
        memories = self.store.all()

        if not memories:
            return "I don't have any saved memories, Sir."

        lines = [
            f"{index}. {memory['text']}"
            for index, memory in enumerate(
                memories,
                start=1,
            )
        ]

        return (
            "Here is what I remember, Sir:\n"
            + "\n".join(lines)
        )

    def forget(self, query):
        if not isinstance(query, str):
            return False

        query = query.strip().lower()

        if not query:
            return False

        memories = self.store.all()

        for memory in memories:
            if memory["text"].strip().lower() == query:
                return self.store.delete(
                    memory["id"]
                )

        return False

    def forget_all(self):
        self.store.clear()
