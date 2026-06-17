"""CRUD use cases for thoughts."""

from __future__ import annotations

from cydyt.core.clock import Clock
from cydyt.core.errors import NotFoundError, ValidationError

from ..entities import Thought, ThoughtBundle
from ..repositories import (
    GoalsRepository,
    IdeasRepository,
    TasksRepository,
    ThoughtQuery,
    ThoughtsRepository,
)

_EDITABLE_FIELDS = {"summary", "category", "tags", "priority", "archived", "favorite"}
# Fields that may legitimately be set to None; for all others a None in the patch
# means "not provided" and is ignored rather than wiping a required value.
_NULLABLE_FIELDS = {"summary"}


class ListThoughtsUseCase:
    def __init__(self, thoughts: ThoughtsRepository) -> None:
        self._thoughts = thoughts

    def execute(self, user_id: str, query: ThoughtQuery) -> list[Thought]:
        return self._thoughts.list(user_id, query)


class GetThoughtUseCase:
    """Thought detail: the thought plus everything extracted from it."""

    def __init__(
        self,
        thoughts: ThoughtsRepository,
        tasks: TasksRepository,
        goals: GoalsRepository,
        ideas: IdeasRepository,
    ) -> None:
        self._thoughts = thoughts
        self._tasks = tasks
        self._goals = goals
        self._ideas = ideas

    def execute(self, user_id: str, thought_id: str) -> ThoughtBundle:
        thought = self._thoughts.get(user_id, thought_id)
        if thought is None:
            raise NotFoundError("Thought not found")
        return ThoughtBundle(
            thought=thought,
            tasks=self._tasks.list_for_thought(user_id, thought_id),
            goals=self._goals.list_for_thought(user_id, thought_id),
            ideas=self._ideas.list_for_thought(user_id, thought_id),
        )


class UpdateThoughtUseCase:
    def __init__(self, thoughts: ThoughtsRepository, clock: Clock) -> None:
        self._thoughts = thoughts
        self._clock = clock

    def execute(self, user_id: str, thought_id: str, changes: dict) -> Thought:
        thought = self._thoughts.get(user_id, thought_id)
        if thought is None:
            raise NotFoundError("Thought not found")

        unknown = set(changes) - _EDITABLE_FIELDS
        if unknown:
            raise ValidationError(f"Cannot update fields: {', '.join(sorted(unknown))}")

        for key, value in changes.items():
            if value is None and key not in _NULLABLE_FIELDS:
                if key == "tags":
                    value = []
                else:
                    continue
            if key == "category" and isinstance(value, str):
                value = value.strip()
                if not value:
                    raise ValidationError("category must not be empty")
            if key == "summary" and isinstance(value, str):
                # Normalize whitespace-only summary to null rather than storing blanks.
                value = value.strip() or None
            setattr(thought, key, value)
        thought.updated_at = self._clock.now()
        return self._thoughts.update(thought)


class DeleteThoughtUseCase:
    """Delete a thought and cascade to its extracted entities.

    The cascade is explicit because tasks/goals/ideas are separate collections
    (brief section 6 calls this out as an easy step to forget).
    """

    def __init__(
        self,
        thoughts: ThoughtsRepository,
        tasks: TasksRepository,
        goals: GoalsRepository,
        ideas: IdeasRepository,
    ) -> None:
        self._thoughts = thoughts
        self._tasks = tasks
        self._goals = goals
        self._ideas = ideas

    def execute(self, user_id: str, thought_id: str) -> None:
        thought = self._thoughts.get(user_id, thought_id)
        if thought is None:
            raise NotFoundError("Thought not found")
        self._tasks.delete_for_thought(user_id, thought_id)
        self._goals.delete_for_thought(user_id, thought_id)
        self._ideas.delete_for_thought(user_id, thought_id)
        self._thoughts.delete(user_id, thought_id)
