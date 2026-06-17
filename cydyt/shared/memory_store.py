"""Generic, thread-safe in-memory store for user-scoped entities.

Every entity is expected to expose ``id`` and ``user_id`` attributes; the
optional ``thought_id`` enables fan-out delete when a parent thought is removed.
Keeping the scoping logic in one place is what makes per-user data isolation a
property of the storage layer rather than something each query re-implements.
"""

from __future__ import annotations

import threading
from typing import Generic, TypeVar

T = TypeVar("T")


class InMemoryStore(Generic[T]):
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._items: dict[str, T] = {}

    def add(self, item: T) -> T:
        with self._lock:
            self._items[item.id] = item  # type: ignore[attr-defined]
            return item

    def add_many(self, items: list[T]) -> None:
        with self._lock:
            for item in items:
                self._items[item.id] = item  # type: ignore[attr-defined]

    def get(self, user_id: str, item_id: str) -> T | None:
        with self._lock:
            item = self._items.get(item_id)
            if item is not None and item.user_id == user_id:  # type: ignore[attr-defined]
                return item
            return None

    def update(self, item: T) -> T:
        with self._lock:
            self._items[item.id] = item  # type: ignore[attr-defined]
            return item

    def delete(self, user_id: str, item_id: str) -> bool:
        with self._lock:
            item = self._items.get(item_id)
            if item is not None and item.user_id == user_id:  # type: ignore[attr-defined]
                del self._items[item_id]
                return True
            return False

    def all_for_user(self, user_id: str) -> list[T]:
        with self._lock:
            return [i for i in self._items.values() if i.user_id == user_id]  # type: ignore[attr-defined]

    def for_thought(self, user_id: str, thought_id: str) -> list[T]:
        return [
            i for i in self.all_for_user(user_id) if getattr(i, "thought_id", None) == thought_id
        ]

    def delete_for_thought(self, user_id: str, thought_id: str) -> int:
        with self._lock:
            to_delete = [
                i.id  # type: ignore[attr-defined]
                for i in self._items.values()
                if i.user_id == user_id  # type: ignore[attr-defined]
                and getattr(i, "thought_id", None) == thought_id
            ]
            for item_id in to_delete:
                del self._items[item_id]
            return len(to_delete)

    def delete_all_for_user(self, user_id: str) -> int:
        with self._lock:
            to_delete = [
                i.id  # type: ignore[attr-defined]
                for i in self._items.values()
                if i.user_id == user_id  # type: ignore[attr-defined]
            ]
            for item_id in to_delete:
                del self._items[item_id]
            return len(to_delete)
