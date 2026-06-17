"""In-memory AuthRepository implementation.

A faithful stand-in for the Firestore `users` collection. Swapping this for a
Firestore or SQL implementation requires no change to domain or use-case code.
"""

from __future__ import annotations

import threading

from cydyt.core.clock import Clock
from cydyt.core.errors import ConflictError
from cydyt.core.ids import new_id

from ..domain.entities import User
from ..domain.repository import AuthRepository


class InMemoryAuthRepository(AuthRepository):
    def __init__(self, clock: Clock) -> None:
        self._clock = clock
        self._lock = threading.RLock()
        self._users: dict[str, User] = {}
        self._email_index: dict[str, str] = {}
        self._password_hashes: dict[str, str] = {}

    def create(self, *, email: str, display_name: str, password_hash: str) -> User:
        with self._lock:
            # Enforce uniqueness atomically under the lock — the use case's
            # get_by_email pre-check alone is racy under FastAPI's threadpool.
            if email in self._email_index:
                raise ConflictError("Email is already registered")
            user = User(
                id=new_id(),
                email=email,
                display_name=display_name,
                created_at=self._clock.now(),
            )
            self._users[user.id] = user
            self._email_index[email] = user.id
            self._password_hashes[user.id] = password_hash
            return user

    def get_by_id(self, user_id: str) -> User | None:
        with self._lock:
            return self._users.get(user_id)

    def get_by_email(self, email: str) -> User | None:
        with self._lock:
            user_id = self._email_index.get((email or "").strip().lower())
            return self._users.get(user_id) if user_id else None

    def get_password_hash(self, user_id: str) -> str | None:
        with self._lock:
            return self._password_hashes.get(user_id)

    def set_password_hash(self, user_id: str, password_hash: str) -> None:
        with self._lock:
            if user_id in self._users:
                self._password_hashes[user_id] = password_hash

    def update(self, user: User) -> User:
        with self._lock:
            existing = self._users.get(user.id)
            if existing is not None and existing.email != user.email:
                self._email_index.pop(existing.email, None)
                self._email_index[user.email] = user.id
            self._users[user.id] = user
            return user

    def delete(self, user_id: str) -> None:
        with self._lock:
            user = self._users.pop(user_id, None)
            if user is not None:
                self._email_index.pop(user.email, None)
            self._password_hashes.pop(user_id, None)
