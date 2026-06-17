"""CRUD use cases for the derived collections: tasks, goals, ideas.

Read endpoints support the "all open tasks across thoughts" style queries the
separate-collections schema was chosen to enable.
"""

from __future__ import annotations

from cydyt.core.errors import NotFoundError, ValidationError

from ..entities import (
    Goal,
    GoalStatus,
    Idea,
    Priority,
    Task,
    TaskStatus,
)
from ..repositories import GoalsRepository, IdeasRepository, TasksRepository

_TASK_EDITABLE = {"title", "status", "priority", "due_date"}
_TASK_NULLABLE = {"due_date"}
_GOAL_EDITABLE = {"title", "status"}
_IDEA_EDITABLE = {"title", "category"}
_IDEA_NULLABLE = {"category"}


def _apply_changes(
    entity,
    changes: dict,
    editable: set[str],
    nullable: frozenset[str] = frozenset(),
    *,
    required_text: frozenset[str] = frozenset(),
    nullable_text: frozenset[str] = frozenset(),
) -> None:
    unknown = set(changes) - editable
    if unknown:
        raise ValidationError(f"Cannot update fields: {', '.join(sorted(unknown))}")
    for key, value in changes.items():
        # None on a non-nullable field means "not provided" — skip it.
        if value is None and key not in nullable:
            continue
        if isinstance(value, str) and (key in required_text or key in nullable_text):
            value = value.strip()
            if not value:
                if key in nullable_text:
                    value = None
                else:
                    raise ValidationError(f"{key} must not be empty")
        setattr(entity, key, value)


# ----------------------------------------------------------------- tasks
class ListTasksUseCase:
    def __init__(self, tasks: TasksRepository) -> None:
        self._tasks = tasks

    def execute(
        self,
        user_id: str,
        *,
        status: TaskStatus | None = None,
        priority: Priority | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Task]:
        return self._tasks.list(
            user_id, status=status, priority=priority, limit=limit, offset=offset
        )


class UpdateTaskUseCase:
    def __init__(self, tasks: TasksRepository) -> None:
        self._tasks = tasks

    def execute(self, user_id: str, task_id: str, changes: dict) -> Task:
        task = self._tasks.get(user_id, task_id)
        if task is None:
            raise NotFoundError("Task not found")
        _apply_changes(
            task,
            changes,
            _TASK_EDITABLE,
            frozenset(_TASK_NULLABLE),
            required_text=frozenset({"title"}),
        )
        return self._tasks.update(task)


class DeleteTaskUseCase:
    def __init__(self, tasks: TasksRepository) -> None:
        self._tasks = tasks

    def execute(self, user_id: str, task_id: str) -> None:
        if not self._tasks.delete(user_id, task_id):
            raise NotFoundError("Task not found")


# ----------------------------------------------------------------- goals
class ListGoalsUseCase:
    def __init__(self, goals: GoalsRepository) -> None:
        self._goals = goals

    def execute(
        self,
        user_id: str,
        *,
        status: GoalStatus | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Goal]:
        return self._goals.list(user_id, status=status, limit=limit, offset=offset)


class UpdateGoalUseCase:
    def __init__(self, goals: GoalsRepository) -> None:
        self._goals = goals

    def execute(self, user_id: str, goal_id: str, changes: dict) -> Goal:
        goal = self._goals.get(user_id, goal_id)
        if goal is None:
            raise NotFoundError("Goal not found")
        _apply_changes(goal, changes, _GOAL_EDITABLE, required_text=frozenset({"title"}))
        return self._goals.update(goal)


class DeleteGoalUseCase:
    def __init__(self, goals: GoalsRepository) -> None:
        self._goals = goals

    def execute(self, user_id: str, goal_id: str) -> None:
        if not self._goals.delete(user_id, goal_id):
            raise NotFoundError("Goal not found")


# ----------------------------------------------------------------- ideas
class ListIdeasUseCase:
    def __init__(self, ideas: IdeasRepository) -> None:
        self._ideas = ideas

    def execute(
        self,
        user_id: str,
        *,
        category: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Idea]:
        return self._ideas.list(user_id, category=category, limit=limit, offset=offset)


class UpdateIdeaUseCase:
    def __init__(self, ideas: IdeasRepository) -> None:
        self._ideas = ideas

    def execute(self, user_id: str, idea_id: str, changes: dict) -> Idea:
        idea = self._ideas.get(user_id, idea_id)
        if idea is None:
            raise NotFoundError("Idea not found")
        _apply_changes(
            idea,
            changes,
            _IDEA_EDITABLE,
            frozenset(_IDEA_NULLABLE),
            required_text=frozenset({"title"}),
            nullable_text=frozenset({"category"}),
        )
        return self._ideas.update(idea)


class DeleteIdeaUseCase:
    def __init__(self, ideas: IdeasRepository) -> None:
        self._ideas = ideas

    def execute(self, user_id: str, idea_id: str) -> None:
        if not self._ideas.delete(user_id, idea_id):
            raise NotFoundError("Idea not found")
