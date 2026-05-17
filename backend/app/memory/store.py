"""Thread-safe in-memory key/value store keyed by user_id.

No persistence is required by the assignment. We use a process-local dict
guarded by a lock. Each user's profile is fully isolated from others.
"""
from __future__ import annotations

import threading
from typing import Any


class MemoryStore:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._data: dict[str, dict[str, Any]] = {}

    def get(self, user_id: str) -> dict[str, Any]:
        with self._lock:
            return dict(self._data.get(user_id, {}))

    def update(self, user_id: str, attrs: dict[str, Any]) -> dict[str, Any]:
        """Merge non-null attributes. Latest non-null value wins."""
        with self._lock:
            current = self._data.setdefault(user_id, {})
            for k, v in attrs.items():
                if v is not None:
                    current[k] = v
            return dict(current)

    def reset(self, user_id: str) -> None:
        with self._lock:
            self._data.pop(user_id, None)

    def reset_all(self) -> None:
        with self._lock:
            self._data.clear()


# Module-level singleton
memory_store = MemoryStore()
