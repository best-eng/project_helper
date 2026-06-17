"""Repository interfaces for thoughts and their derived collections.

Separate interfaces per collection (ISP). All reads/writes are scoped by
``user_id`` so a repository can never return another user's data — the same
guarantee the Firestore security rules enforce server-side.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from .entities import Goal, GoalStatus, Idea, Priority, Task, TaskStatus, Thought, ThoughtStatus


@dataclass
class ThoughtQuery:
    archived: bool | None = None
    favorite: bool | None = None
    category: str | None = None
    priority: Priority | None = None
    status: ThoughtStatus | None = None
    search: str | None = None
    limit: int = 50
    offset: int = 0


class ThoughtsRepository(ABC):
    @abstractmethod
    def add(self, thought: Thought) -> Thought: ...

    @abstractmethod
    def get(self, user_id: str, thought_id: str) -> Thought | None: ...

    @abstractmethod
    def update(self, thought: Thought) -> Thought: ...

    @abstractmethod
    def delete(self, user_id: str, thought_id: str) -> bool: ...

    @abstractmethod
    def list(self, user_id: str, query: ThoughtQuery) -> list[Thought]: ...

    @abstractmethod
    def list_all(self, user_id: str) -> list[Thought]: ...

    @abstractmethod
    def delete_all_for_user(self, user_id: str) -> int: ...


class TasksRepository(ABC):
    @abstractmethod
    def add_many(self, tasks: list[Task]) -> None: ...

    @abstractmethod
    def get(self, user_id: str, task_id: str) -> Task | None: ...

    @abstractmethod
    def update(self, task: Task) -> Task: ...

    @abstractmethod
    def delete(self, user_id: str, task_id: str) -> bool: ...

    @abstractmethod
    def list(
        self,
        user_id: str,
        *,
        status: TaskStatus | None = None,
        priority: Priority | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Task]: ...

    @abstractmethod
    def list_for_thought(self, user_id: str, thought_id: str) -> list[Task]: ...

    @abstractmethod
    def list_all(self, user_id: str) -> list[Task]: ...

    @abstractmethod
    def delete_for_thought(self, user_id: str, thought_id: str) -> int: ...

    @abstractmethod
    def delete_all_for_user(self, user_id: str) -> int: ...


class GoalsRepository(ABC):
    @abstractmethod
    def add_many(self, goals: list[Goal]) -> None: ...

    @abstractmethod
    def get(self, user_id: str, goal_id: str) -> Goal | None: ...

    @abstractmethod
    def update(self, goal: Goal) -> Goal: ...

    @abstractmethod
    def delete(self, user_id: str, goal_id: str) -> bool: ...

    @abstractmethod
    def list(
        self,
        user_id: str,
        *,
        status: GoalStatus | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Goal]: ...

    @abstractmethod
    def list_for_thought(self, user_id: str, thought_id: str) -> list[Goal]: ...

    @abstractmethod
    def list_all(self, user_id: str) -> list[Goal]: ...

    @abstractmethod
    def delete_for_thought(self, user_id: str, thought_id: str) -> int: ...

    @abstractmethod
    def delete_all_for_user(self, user_id: str) -> int: ...


class IdeasRepository(ABC):
    @abstractmethod
    def add_many(self, ideas: list[Idea]) -> None: ...

    @abstractmethod
    def get(self, user_id: str, idea_id: str) -> Idea | None: ...

    @abstractmethod
    def update(self, idea: Idea) -> Idea: ...

    @abstractmethod
    def delete(self, user_id: str, idea_id: str) -> bool: ...

    @abstractmethod
    def list(
        self,
        user_id: str,
        *,
        category: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Idea]: ...

    @abstractmethod
    def list_for_thought(self, user_id: str, thought_id: str) -> list[Idea]: ...

    @abstractmethod
    def list_all(self, user_id: str) -> list[Idea]: ...

    @abstractmethod
    def delete_for_thought(self, user_id: str, thought_id: str) -> int: ...

    @abstractmethod
    def delete_all_for_user(self, user_id: str) -> int: ...
