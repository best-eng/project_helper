"""In-memory StorageRepository implementation."""

from __future__ import annotations

import threading

from cydyt.core.ids import new_id

from ..domain.storage import StorageRepository


class InMemoryStorageRepository(StorageRepository):
    def __init__(self) -> None:
        self._lock = threading.RLock()
        # path -> (user_id, data)
        self._blobs: dict[str, tuple[str, bytes]] = {}

    def save(self, user_id: str, filename: str, data: bytes) -> str:
        path = f"users/{user_id}/audio/{new_id()}_{filename}"
        with self._lock:
            self._blobs[path] = (user_id, data)
        return path

    def load(self, user_id: str, path: str) -> bytes | None:
        with self._lock:
            entry = self._blobs.get(path)
            if entry is not None and entry[0] == user_id:
                return entry[1]
            return None

    def delete(self, user_id: str, path: str) -> bool:
        with self._lock:
            entry = self._blobs.get(path)
            if entry is not None and entry[0] == user_id:
                del self._blobs[path]
                return True
            return False

    def delete_all_for_user(self, user_id: str) -> int:
        with self._lock:
            paths = [p for p, (uid, _) in self._blobs.items() if uid == user_id]
            for path in paths:
                del self._blobs[path]
            return len(paths)
