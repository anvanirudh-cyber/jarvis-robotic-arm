import logging
import re


logger = logging.getLogger(__name__)


class MemoryRetriever:

    STOP_WORDS = {
        "the",
        "a",
        "an",
        "and",
        "or",
        "is",
        "are",
        "am",
        "i",
        "me",
        "my",
        "you",
        "your",
        "to",
        "for",
        "of",
        "in",
        "on",
        "at",
        "with",
        "that",
        "this",
        "it",
        "do",
        "does",
        "what",
        "where",
        "when",
        "how",
        "can",
        "could",
        "would",
        "should",
        "please",
    }

    def __init__(self, store):
        self.store = store

    def retrieve(self, query, limit=3):
        if not isinstance(query, str):
            return []

        query = query.strip()

        if not query:
            return []

        memories = self.store.all()

        if not memories:
            return []

        query_words = self._keywords(query)

        if not query_words:
            return []

        scored = []

        for memory in memories:
            text = memory.get("text", "")

            memory_words = self._keywords(text)

            if not memory_words:
                continue

            score = self._score(
                query_words,
                memory_words,
            )

            if score > 0:
                scored.append(
                    (score, memory)
                )

        scored.sort(
            key=lambda item: item[0],
            reverse=True,
        )

        results = [
            memory
            for _, memory in scored[:limit]
        ]

        logger.info(
            "Memory retrieval: query_words=%d matches=%d",
            len(query_words),
            len(results),
        )

        return results

    def _keywords(self, text):
        words = re.findall(
            r"[a-zA-Z0-9']+",
            text.lower(),
        )

        return {
            word
            for word in words
            if (
                len(word) > 2
                and word not in self.STOP_WORDS
            )
        }

    def _score(self, query_words, memory_words):
        overlap = query_words.intersection(
            memory_words
        )

        if not overlap:
            return 0

        return len(overlap) / len(query_words)