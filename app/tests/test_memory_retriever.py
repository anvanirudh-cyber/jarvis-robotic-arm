import unittest
from unittest.mock import Mock

from src.memory.memory_retriever import MemoryRetriever


class TestMemoryRetriever(unittest.TestCase):

    def setUp(self):
        self.store = Mock()

        self.store.all.return_value = [
            {
                "id": "mem_1",
                "text": (
                    "I prefer Indian food "
                    "when traveling."
                ),
            },
            {
                "id": "mem_2",
                "text": (
                    "I prefer scenic routes "
                    "when traveling."
                ),
            },
            {
                "id": "mem_3",
                "text": (
                    "I like badminton."
                ),
            },
        ]

        self.retriever = MemoryRetriever(
            self.store
        )

    def test_retrieves_relevant_memory(self):
        results = self.retriever.retrieve(
            "What food do I prefer when traveling?"
        )

        self.assertGreaterEqual(
            len(results),
            1,
        )

        self.assertEqual(
            results[0]["id"],
            "mem_1",
        )

    def test_retrieves_scenic_route_memory(self):
        results = self.retriever.retrieve(
            "I am planning a scenic trip."
        )

        self.assertGreaterEqual(
            len(results),
            1,
        )

        self.assertEqual(
            results[0]["id"],
            "mem_2",
        )

    def test_unrelated_query_returns_no_memory(self):
        results = self.retriever.retrieve(
            "What is the weather today?"
        )

        self.assertEqual(
            results,
            [],
        )

    def test_empty_query_returns_no_memory(self):
        results = self.retriever.retrieve("")

        self.assertEqual(
            results,
            [],
        )

    def test_non_string_query_returns_no_memory(self):
        results = self.retriever.retrieve(None)

        self.assertEqual(
            results,
            [],
        )

    def test_limit_is_respected(self):
        results = self.retriever.retrieve(
            "I prefer things when traveling.",
            limit=1,
        )

        self.assertLessEqual(
            len(results),
            1,
        )

    def test_empty_store_returns_no_memory(self):
        self.store.all.return_value = []

        results = self.retriever.retrieve(
            "Indian food"
        )

        self.assertEqual(
            results,
            [],
        )


if __name__ == "__main__":
    unittest.main()