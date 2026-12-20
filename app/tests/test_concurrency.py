from concurrent.futures import ThreadPoolExecutor
import json
import os
import tempfile
import threading
import time
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import Mock, patch

os.environ.setdefault("JARVIS_TAILSCALE_USER", "test@example.com")

from src import api
from src.memory.memory_store import MemoryStore


class TestConcurrency(unittest.TestCase):
    def test_concurrent_memory_store_initialization(self):
        worker_count = 8
        barrier = threading.Barrier(worker_count)

        with tempfile.TemporaryDirectory() as directory:
            file_path = Path(directory) / "nested" / "memories.json"

            def initialize_store():
                barrier.wait(timeout=2)
                return MemoryStore(file_path)

            with ThreadPoolExecutor(max_workers=worker_count) as executor:
                futures = [
                    executor.submit(initialize_store)
                    for _ in range(worker_count)
                ]
                stores = [future.result(timeout=2) for future in futures]

            self.assertTrue(file_path.is_file())
            self.assertEqual(
                json.loads(file_path.read_text(encoding="utf-8")),
                [],
            )
            self.assertEqual(
                [store.all() for store in stores],
                [[]] * worker_count,
            )

    def test_cleanup_and_save_are_serialized(self):
        with tempfile.TemporaryDirectory() as directory:
            store = MemoryStore(Path(directory) / "memories.json")
            store.add_temporary(
                "expired",
                (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat(),
            )

            cleanup_started = threading.Event()
            release_cleanup = threading.Event()
            original_save = store._save_unlocked

            def blocked_save(memories):
                cleanup_started.set()
                release_cleanup.wait(2)
                original_save(memories)

            store._save_unlocked = blocked_save
            cleanup_thread = threading.Thread(target=store.cleanup_expired)
            cleanup_thread.start()
            self.assertTrue(cleanup_started.wait(1))

            writer_started = threading.Event()

            def add_memory():
                writer_started.set()
                store.add("new")

            add_thread = threading.Thread(target=add_memory)
            add_thread.start()
            self.assertTrue(writer_started.wait(1))
            self.assertTrue(add_thread.is_alive())

            release_cleanup.set()
            cleanup_thread.join(2)
            add_thread.join(2)
            self.assertEqual(
                {memory["text"] for memory in store.all()},
                {"new"},
            )

    def test_chat_requests_share_the_api_lock(self):
        active = 0
        maximum_active = 0
        state_lock = threading.Lock()
        entered = threading.Event()

        def think(message):
            nonlocal active, maximum_active
            with state_lock:
                active += 1
                maximum_active = max(maximum_active, active)
                entered.set()
            time.sleep(0.05)
            with state_lock:
                active -= 1
            return Mock(text=message, metadata={})

        fake_brain = Mock()
        fake_brain.think.side_effect = think
        request = api.MessageRequest(message="hello")

        with patch.object(api, "brain", fake_brain):
            first = threading.Thread(target=api.chat, args=(request, None))
            second = threading.Thread(target=api.chat, args=(request, None))
            first.start()
            self.assertTrue(entered.wait(1))
            second.start()
            first.join(2)
            second.join(2)

        self.assertEqual(maximum_active, 1)
        self.assertEqual(fake_brain.think.call_count, 2)


if __name__ == "__main__":
    unittest.main()
