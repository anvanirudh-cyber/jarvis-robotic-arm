import os
import json
import logging
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from threading import RLock
from uuid import uuid4


logger = logging.getLogger(__name__)


MEMORY_TYPE_CONVERSATION = "conversation"
MEMORY_TYPE_TEMPORARY = "temporary"
MEMORY_TYPE_PERMANENT = "permanent"

VALID_MEMORY_TYPES = {
    MEMORY_TYPE_CONVERSATION,
    MEMORY_TYPE_TEMPORARY,
    MEMORY_TYPE_PERMANENT,
}

DEFAULT_CONVERSATION_RETENTION_DAYS = 7


class MemoryStore:

    _lock = RLock()

    def __init__(self, file_path=None):
        self.file_path = Path(file_path) if file_path else (
            Path(__file__).resolve().parents[2] / "data" / "memories.json"
        )

        self.file_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        self._ensure_file()

    def _ensure_file(self):
        with self._lock:
            try:
                with self.file_path.open("x", encoding="utf-8") as file:
                    file.write("[]")
            except FileExistsError:
                pass

    def _load(self):
        with self._lock:
            return self._load_unlocked()

    def _load_unlocked(self):
        try:
            content = self.file_path.read_text(
                encoding="utf-8",
            )

            memories = json.loads(content)

            if not isinstance(memories, list):
                logger.warning(
                    "Memory store contains invalid data."
                )
                return []

            return memories

        except (OSError, json.JSONDecodeError):
            logger.exception(
                "Unable to read memory store."
            )
            return []

    def _save(self, memories):
        with self._lock:
            self._save_unlocked(memories)

    def _save_unlocked(self, memories):
        content = json.dumps(memories, indent=2, ensure_ascii=False)
        temporary_path = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=self.file_path.parent,
                delete=False,
            ) as temporary:
                temporary.write(content)
                temporary.flush()
                os.fsync(temporary.fileno())
                temporary_path = temporary.name
            os.replace(temporary_path, self.file_path)
        finally:
            if temporary_path and os.path.exists(temporary_path):
                os.unlink(temporary_path)

    def _now(self):
        return datetime.now(
            timezone.utc
        )

    def _parse_datetime(self, value):
        if not value:
            return None

        try:
            parsed = datetime.fromisoformat(
                value.replace(
                    "Z",
                    "+00:00",
                )
            )

            if parsed.tzinfo is None:
                parsed = parsed.replace(
                    tzinfo=timezone.utc
                )

            return parsed.astimezone(
                timezone.utc
            )

        except (
            TypeError,
            ValueError,
        ):
            logger.warning(
                "Invalid memory expiration timestamp: %s",
                value,
            )
            return None

    def _is_expired(
        self,
        memory,
        now=None,
    ):
        expires_at = memory.get(
            "expires_at"
        )

        if expires_at is None:
            return False

        expires_at_datetime = (
            self._parse_datetime(
                expires_at
            )
        )

        if expires_at_datetime is None:
            return False

        if now is None:
            now = self._now()

        return expires_at_datetime <= now

    def _validate_memory_type(
        self,
        memory_type,
    ):
        if memory_type not in VALID_MEMORY_TYPES:
            raise ValueError(
                "Invalid memory type: "
                f"{memory_type}"
            )

    def cleanup_expired(self):
        with self._lock:
            memories = self._load_unlocked()
            now = self._now()

            active_memories = [
                memory
                for memory in memories
                if not self._is_expired(
                    memory,
                    now,
                )
            ]

            removed_count = (
                len(memories)
                - len(active_memories)
            )

            if removed_count > 0:
                self._save_unlocked(
                    active_memories
                )

                logger.info(
                    "Removed %d expired memories.",
                    removed_count,
                )

            return removed_count

    def add(
        self,
        text,
        memory_type=MEMORY_TYPE_PERMANENT,
        expires_at=None,
    ):
        text = text.strip()

        if not text:
            raise ValueError(
                "Memory text cannot be empty."
            )

        self._validate_memory_type(
            memory_type
        )

        if (
            memory_type
            == MEMORY_TYPE_PERMANENT
        ):
            expires_at = None

        elif expires_at is not None:
            expires_at = (
                self._parse_datetime(
                    expires_at
                )
            )

            if expires_at is None:
                raise ValueError(
                    "Invalid expiration time."
                )

            expires_at = (
                expires_at.isoformat()
            )

        now = self._now()

        memory = {
            "id": (
                f"mem_{uuid4().hex[:8]}"
            ),
            "text": text,
            "memory_type": memory_type,
            "created_at": now.isoformat(),
            "updated_at": now.isoformat(),
            "expires_at": expires_at,
        }

        with self._lock:
            memories = self._load_unlocked()
            memories.append(memory)
            self._save_unlocked(memories)

        logger.info(
            "Memory saved: %s (%s)",
            memory["id"],
            memory_type,
        )

        return memory

    def add_conversation(
        self,
        text,
        retention_days=(
            DEFAULT_CONVERSATION_RETENTION_DAYS
        ),
    ):
        if retention_days <= 0:
            raise ValueError(
                "Conversation retention "
                "must be greater than zero."
            )

        expires_at = (
            self._now()
            + timedelta(
                days=retention_days
            )
        )

        return self.add(
            text,
            memory_type=(
                MEMORY_TYPE_CONVERSATION
            ),
            expires_at=(
                expires_at.isoformat()
            ),
        )

    def add_temporary(
        self,
        text,
        expires_at,
    ):
        if expires_at is None:
            raise ValueError(
                "Temporary memories "
                "require an expiration time."
            )

        return self.add(
            text,
            memory_type=(
                MEMORY_TYPE_TEMPORARY
            ),
            expires_at=expires_at,
        )

    def all(self):
        return self._load()

    def active(self):
        self.cleanup_expired()

        return self._load()

    def search(
        self,
        query,
    ):
        query = query.strip().lower()

        if not query:
            return []

        results = []

        for memory in self.active():
            text = memory.get(
                "text",
                "",
            ).lower()

            if query in text:
                results.append(
                    memory
                )

        return results

    def delete(
        self,
        memory_id,
    ):
        with self._lock:
            memories = self._load_unlocked()

            remaining = [
                memory
                for memory in memories
                if memory.get("id")
                != memory_id
            ]

            if (
                len(remaining)
                == len(memories)
            ):
                return False

            self._save_unlocked(
                remaining
            )

        logger.info(
            "Memory deleted: %s",
            memory_id,
        )

        return True

    def clear(self):
        with self._lock:
            self._save_unlocked([])

        logger.info(
            "All memories deleted."
        )
