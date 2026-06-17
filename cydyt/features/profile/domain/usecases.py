"""Profile use cases: settings update, data export, account deletion."""

from __future__ import annotations

from cydyt.core.clock import Clock
from cydyt.core.errors import NotFoundError, ValidationError
from cydyt.features.auth.domain.entities import User
from cydyt.features.auth.domain.repository import AuthRepository
from cydyt.features.capture.domain.storage import StorageRepository
from cydyt.features.thoughts.domain.repositories import (
    GoalsRepository,
    IdeasRepository,
    TasksRepository,
    ThoughtsRepository,
)
from cydyt.shared.serialization import to_jsonable

_PROFILE_EDITABLE = {"display_name", "photo_url", "onboarding_completed"}
_PROFILE_NULLABLE = {"photo_url"}


class UpdateProfileUseCase:
    def __init__(self, auth: AuthRepository) -> None:
        self._auth = auth

    def execute(self, user_id: str, changes: dict) -> User:
        user = self._auth.get_by_id(user_id)
        if user is None:
            raise NotFoundError("User not found")
        unknown = set(changes) - _PROFILE_EDITABLE
        if unknown:
            raise ValidationError(f"Cannot update fields: {', '.join(sorted(unknown))}")
        for key, value in changes.items():
            if value is None and key not in _PROFILE_NULLABLE:
                continue
            setattr(user, key, value)
        return self._auth.update(user)


class ExportUserDataUseCase:
    """exportUserData: a full JSON dump of everything owned by the user.

    A production build would upload this to Storage and return a signed URL; the
    backend returns the dump inline.
    """

    def __init__(
        self,
        auth: AuthRepository,
        thoughts: ThoughtsRepository,
        tasks: TasksRepository,
        goals: GoalsRepository,
        ideas: IdeasRepository,
        clock: Clock,
    ) -> None:
        self._auth = auth
        self._thoughts = thoughts
        self._tasks = tasks
        self._goals = goals
        self._ideas = ideas
        self._clock = clock

    def execute(self, user_id: str) -> dict:
        user = self._auth.get_by_id(user_id)
        if user is None:
            raise NotFoundError("User not found")
        return {
            "export_version": 1,
            "generated_at": self._clock.now().isoformat(),
            "user": to_jsonable(user),
            "thoughts": [to_jsonable(t) for t in self._thoughts.list_all(user_id)],
            "tasks": [to_jsonable(t) for t in self._tasks.list_all(user_id)],
            "goals": [to_jsonable(g) for g in self._goals.list_all(user_id)],
            "ideas": [to_jsonable(i) for i in self._ideas.list_all(user_id)],
        }


class DeleteAccountUseCase:
    """deleteAccount: cascade across every collection + storage + the user.

    The per-collection deletes are explicit because they are separate
    collections — exactly the step the brief warns is easy to forget.
    """

    def __init__(
        self,
        auth: AuthRepository,
        thoughts: ThoughtsRepository,
        tasks: TasksRepository,
        goals: GoalsRepository,
        ideas: IdeasRepository,
        storage: StorageRepository,
    ) -> None:
        self._auth = auth
        self._thoughts = thoughts
        self._tasks = tasks
        self._goals = goals
        self._ideas = ideas
        self._storage = storage

    def execute(self, user_id: str) -> dict:
        if self._auth.get_by_id(user_id) is None:
            raise NotFoundError("User not found")
        deleted = {
            "thoughts": self._thoughts.delete_all_for_user(user_id),
            "tasks": self._tasks.delete_all_for_user(user_id),
            "goals": self._goals.delete_all_for_user(user_id),
            "ideas": self._ideas.delete_all_for_user(user_id),
            "audio_files": self._storage.delete_all_for_user(user_id),
        }
        self._auth.delete(user_id)
        return deleted
