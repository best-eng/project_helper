"""Thoughts domain entities + AI extraction value objects.

Mirrors the Firestore schema from the brief (section 5): `thoughts`, `tasks`,
`goals`, `ideas` are independent collections referencing `thought_id`, not nested
arrays — this keeps cross-thought queries (e.g. "all open tasks") cheap.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum


class Priority(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class ThoughtSource(StrEnum):
    VOICE = "voice"
    TEXT = "text"


class ThoughtStatus(StrEnum):
    PROCESSING = "processing"
    PROCESSED = "processed"
    FAILED = "failed"


class TaskStatus(StrEnum):
    OPEN = "open"
    DONE = "done"


class GoalStatus(StrEnum):
    ACTIVE = "active"
    ACHIEVED = "achieved"
    ABANDONED = "abandoned"


@dataclass
class Thought:
    id: str
    user_id: str
    raw_text: str
    category: str
    priority: Priority
    source: ThoughtSource
    status: ThoughtStatus
    created_at: datetime
    updated_at: datetime
    summary: str | None = None
    tags: list[str] = field(default_factory=list)
    audio_url: str | None = None
    archived: bool = False
    favorite: bool = False


@dataclass
class Task:
    id: str
    user_id: str
    thought_id: str
    title: str
    status: TaskStatus
    priority: Priority
    created_at: datetime
    due_date: datetime | None = None


@dataclass
class Goal:
    id: str
    user_id: str
    thought_id: str
    title: str
    status: GoalStatus
    created_at: datetime


@dataclass
class Idea:
    id: str
    user_id: str
    thought_id: str
    title: str
    created_at: datetime
    category: str | None = None


# --- AI extraction value objects (the validated contract of AIProvider) ---


@dataclass
class ExtractedTask:
    title: str
    priority: Priority = Priority.MEDIUM
    due_date: datetime | None = None


@dataclass
class ExtractedGoal:
    title: str


@dataclass
class ExtractedIdea:
    title: str
    category: str | None = None


@dataclass
class AIExtraction:
    summary: str
    category: str
    priority: Priority
    tags: list[str] = field(default_factory=list)
    tasks: list[ExtractedTask] = field(default_factory=list)
    goals: list[ExtractedGoal] = field(default_factory=list)
    ideas: list[ExtractedIdea] = field(default_factory=list)


@dataclass
class ThoughtBundle:
    """A thought together with the entities extracted from it."""

    thought: Thought
    tasks: list[Task] = field(default_factory=list)
    goals: list[Goal] = field(default_factory=list)
    ideas: list[Idea] = field(default_factory=list)
