"""In-memory implementations of the thoughts/tasks/goals/ideas repositories.

Sorting matches the composite indexes in the brief (createdAt DESC). Each class
wraps the shared, user-scoped :class:`InMemoryStore`.
"""

from __future__ import annotations

from cydyt.shared.memory_store import InMemoryStore

from ..domain.entities import Goal, GoalStatus, Idea, Priority, Task, TaskStatus, Thought
from ..domain.repositories import (
    GoalsRepository,
    IdeasRepository,
    TasksRepository,
    ThoughtQuery,
    ThoughtsRepository,
)


def _newest_first(items: list) -> list:
    return sorted(items, key=lambda i: i.created_at, reverse=True)


class InMemoryThoughtsRepository(ThoughtsRepository):
    def __init__(self) -> None:
        self._store: InMemoryStore[Thought] = InMemoryStore()

    def add(self, thought: Thought) -> Thought:
        return self._store.add(thought)

    def get(self, user_id: str, thought_id: str) -> Thought | None:
        return self._store.get(user_id, thought_id)

    def update(self, thought: Thought) -> Thought:
        return self._store.update(thought)

    def delete(self, user_id: str, thought_id: str) -> bool:
        return self._store.delete(user_id, thought_id)

    def list(self, user_id: str, query: ThoughtQuery) -> list[Thought]:
        items = self._store.all_for_user(user_id)
        items = [t for t in items if self._matches(t, query)]
        items = _newest_first(items)
        return items[query.offset : query.offset + query.limit]

    def list_all(self, user_id: str) -> list[Thought]:
        return self._store.all_for_user(user_id)

    def delete_all_for_user(self, user_id: str) -> int:
        return self._store.delete_all_for_user(user_id)

    @staticmethod
    def _matches(thought: Thought, query: ThoughtQuery) -> bool:
        if query.archived is not None and thought.archived != query.archived:
            return False
        if query.favorite is not None and thought.favorite != query.favorite:
            return False
        if query.category is not None and thought.category != query.category:
            return False
        if query.priority is not None and thought.priority != query.priority:
            return False
        if query.status is not None and thought.status != query.status:
            return False
        if query.search:
            term = query.search.lower()
            haystack = " ".join(
                [
                    thought.raw_text or "",
                    thought.summary or "",
                    thought.category or "",
                    " ".join(thought.tags),
                ]
            ).lower()
            if term not in haystack:
                return False
        return True


class InMemoryTasksRepository(TasksRepository):
    def __init__(self) -> None:
        self._store: InMemoryStore[Task] = InMemoryStore()

    def add_many(self, tasks: list[Task]) -> None:
        self._store.add_many(tasks)

    def get(self, user_id: str, task_id: str) -> Task | None:
        return self._store.get(user_id, task_id)

    def update(self, task: Task) -> Task:
        return self._store.update(task)

    def delete(self, user_id: str, task_id: str) -> bool:
        return self._store.delete(user_id, task_id)

    def list(
        self,
        user_id: str,
        *,
        status: TaskStatus | None = None,
        priority: Priority | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Task]:
        items = self._store.all_for_user(user_id)
        if status is not None:
            items = [t for t in items if t.status == status]
        if priority is not None:
            items = [t for t in items if t.priority == priority]
        return _newest_first(items)[offset : offset + limit]

    def list_for_thought(self, user_id: str, thought_id: str) -> list[Task]:
        return _newest_first(self._store.for_thought(user_id, thought_id))

    def list_all(self, user_id: str) -> list[Task]:
        return self._store.all_for_user(user_id)

    def delete_for_thought(self, user_id: str, thought_id: str) -> int:
        return self._store.delete_for_thought(user_id, thought_id)

    def delete_all_for_user(self, user_id: str) -> int:
        return self._store.delete_all_for_user(user_id)


class InMemoryGoalsRepository(GoalsRepository):
    def __init__(self) -> None:
        self._store: InMemoryStore[Goal] = InMemoryStore()

    def add_many(self, goals: list[Goal]) -> None:
        self._store.add_many(goals)

    def get(self, user_id: str, goal_id: str) -> Goal | None:
        return self._store.get(user_id, goal_id)

    def update(self, goal: Goal) -> Goal:
        return self._store.update(goal)

    def delete(self, user_id: str, goal_id: str) -> bool:
        return self._store.delete(user_id, goal_id)

    def list(
        self,
        user_id: str,
        *,
        status: GoalStatus | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Goal]:
        items = self._store.all_for_user(user_id)
        if status is not None:
            items = [g for g in items if g.status == status]
        return _newest_first(items)[offset : offset + limit]

    def list_for_thought(self, user_id: str, thought_id: str) -> list[Goal]:
        return _newest_first(self._store.for_thought(user_id, thought_id))

    def list_all(self, user_id: str) -> list[Goal]:
        return self._store.all_for_user(user_id)

    def delete_for_thought(self, user_id: str, thought_id: str) -> int:
        return self._store.delete_for_thought(user_id, thought_id)

    def delete_all_for_user(self, user_id: str) -> int:
        return self._store.delete_all_for_user(user_id)


class InMemoryIdeasRepository(IdeasRepository):
    def __init__(self) -> None:
        self._store: InMemoryStore[Idea] = InMemoryStore()

    def add_many(self, ideas: list[Idea]) -> None:
        self._store.add_many(ideas)

    def get(self, user_id: str, idea_id: str) -> Idea | None:
        return self._store.get(user_id, idea_id)

    def update(self, idea: Idea) -> Idea:
        return self._store.update(idea)

    def delete(self, user_id: str, idea_id: str) -> bool:
        return self._store.delete(user_id, idea_id)

    def list(
        self,
        user_id: str,
        *,
        category: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Idea]:
        items = self._store.all_for_user(user_id)
        if category is not None:
            items = [i for i in items if i.category == category]
        return _newest_first(items)[offset : offset + limit]

    def list_for_thought(self, user_id: str, thought_id: str) -> list[Idea]:
        return _newest_first(self._store.for_thought(user_id, thought_id))

    def list_all(self, user_id: str) -> list[Idea]:
        return self._store.all_for_user(user_id)

    def delete_for_thought(self, user_id: str, thought_id: str) -> int:
        return self._store.delete_for_thought(user_id, thought_id)

    def delete_all_for_user(self, user_id: str) -> int:
        return self._store.delete_all_for_user(user_id)
