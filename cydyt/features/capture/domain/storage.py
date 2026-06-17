"""StorageRepository interface (domain).

Abstracts blob storage (Firebase Storage in production). Used to persist captured
audio and, critically, to wipe it during account deletion.
"""

from __future__ import annotations

from abc import ABC, abstractmethod


class StorageRepository(ABC):
    @abstractmethod
    def save(self, user_id: str, filename: str, data: bytes) -> str:
        """Persist bytes for a user and return an opaque storage path/url."""

    @abstractmethod
    def load(self, user_id: str, path: str) -> bytes | None: ...

    @abstractmethod
    def delete(self, user_id: str, path: str) -> bool: ...

    @abstractmethod
    def delete_all_for_user(self, user_id: str) -> int: ...
