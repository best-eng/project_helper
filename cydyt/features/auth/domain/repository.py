"""AuthRepository interface (domain).

Stores users and their credential material. Hashing/token logic lives in the
use cases via the injected Security service — the repository only persists.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from .entities import User


class AuthRepository(ABC):
    @abstractmethod
    def create(self, *, email: str, display_name: str, password_hash: str) -> User: ...

    @abstractmethod
    def get_by_id(self, user_id: str) -> User | None: ...

    @abstractmethod
    def get_by_email(self, email: str) -> User | None: ...

    @abstractmethod
    def get_password_hash(self, user_id: str) -> str | None: ...

    @abstractmethod
    def set_password_hash(self, user_id: str, password_hash: str) -> None: ...

    @abstractmethod
    def update(self, user: User) -> User: ...

    @abstractmethod
    def delete(self, user_id: str) -> None: ...
