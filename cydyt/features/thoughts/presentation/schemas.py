"""Request/response schemas for thoughts and derived collections."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from ..domain.entities import (
    Goal,
    GoalStatus,
    Idea,
    Priority,
    Task,
    TaskStatus,
    Thought,
    ThoughtBundle,
    ThoughtSource,
    ThoughtStatus,
)
from ..domain.usecases.analytics import Analytics


# ----------------------------------------------------------------- requests
class ProcessThoughtRequest(BaseModel):
    raw_text: str = Field(min_length=1)
    source: ThoughtSource = ThoughtSource.TEXT
    audio_url: str | None = None


class ThoughtUpdateRequest(BaseModel):
    model_config = {"extra": "forbid"}  # reject unknown/typo fields with 422
    summary: str | None = None
    category: str | None = None
    tags: list[str] | None = None
    priority: Priority | None = None
    archived: bool | None = None
    favorite: bool | None = None


class TaskUpdateRequest(BaseModel):
    model_config = {"extra": "forbid"}
    title: str | None = None
    status: TaskStatus | None = None
    priority: Priority | None = None
    due_date: datetime | None = None


class GoalUpdateRequest(BaseModel):
    model_config = {"extra": "forbid"}
    title: str | None = None
    status: GoalStatus | None = None


class IdeaUpdateRequest(BaseModel):
    model_config = {"extra": "forbid"}
    title: str | None = None
    category: str | None = None


# ---------------------------------------------------------------- responses
class ThoughtResponse(BaseModel):
    id: str
    user_id: str
    raw_text: str
    summary: str | None
    category: str
    tags: list[str]
    priority: Priority
    source: ThoughtSource
    status: ThoughtStatus
    audio_url: str | None
    archived: bool
    favorite: bool
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_entity(cls, t: Thought) -> ThoughtResponse:
        return cls(
            id=t.id,
            user_id=t.user_id,
            raw_text=t.raw_text,
            summary=t.summary,
            category=t.category,
            tags=t.tags,
            priority=t.priority,
            source=t.source,
            status=t.status,
            audio_url=t.audio_url,
            archived=t.archived,
            favorite=t.favorite,
            created_at=t.created_at,
            updated_at=t.updated_at,
        )


class TaskResponse(BaseModel):
    id: str
    user_id: str
    thought_id: str
    title: str
    status: TaskStatus
    priority: Priority
    due_date: datetime | None
    created_at: datetime

    @classmethod
    def from_entity(cls, t: Task) -> TaskResponse:
        return cls(
            id=t.id,
            user_id=t.user_id,
            thought_id=t.thought_id,
            title=t.title,
            status=t.status,
            priority=t.priority,
            due_date=t.due_date,
            created_at=t.created_at,
        )


class GoalResponse(BaseModel):
    id: str
    user_id: str
    thought_id: str
    title: str
    status: GoalStatus
    created_at: datetime

    @classmethod
    def from_entity(cls, g: Goal) -> GoalResponse:
        return cls(
            id=g.id,
            user_id=g.user_id,
            thought_id=g.thought_id,
            title=g.title,
            status=g.status,
            created_at=g.created_at,
        )


class IdeaResponse(BaseModel):
    id: str
    user_id: str
    thought_id: str
    title: str
    category: str | None
    created_at: datetime

    @classmethod
    def from_entity(cls, i: Idea) -> IdeaResponse:
        return cls(
            id=i.id,
            user_id=i.user_id,
            thought_id=i.thought_id,
            title=i.title,
            category=i.category,
            created_at=i.created_at,
        )


class ThoughtBundleResponse(BaseModel):
    thought: ThoughtResponse
    tasks: list[TaskResponse]
    goals: list[GoalResponse]
    ideas: list[IdeaResponse]

    @classmethod
    def from_bundle(cls, bundle: ThoughtBundle) -> ThoughtBundleResponse:
        return cls(
            thought=ThoughtResponse.from_entity(bundle.thought),
            tasks=[TaskResponse.from_entity(t) for t in bundle.tasks],
            goals=[GoalResponse.from_entity(g) for g in bundle.goals],
            ideas=[IdeaResponse.from_entity(i) for i in bundle.ideas],
        )


class DayCountResponse(BaseModel):
    date: str
    count: int


class AnalyticsResponse(BaseModel):
    thoughts_total: int
    thoughts_processed: int
    thoughts_failed: int
    thoughts_processing: int
    thoughts_archived: int
    tasks_open: int
    tasks_done: int
    goals_active: int
    goals_achieved: int
    ideas_total: int
    captures_today: int
    by_category: dict[str, int]
    by_priority: dict[str, int]
    weekly_activity: list[DayCountResponse]

    @classmethod
    def from_entity(cls, a: Analytics) -> AnalyticsResponse:
        return cls(
            thoughts_total=a.thoughts_total,
            thoughts_processed=a.thoughts_processed,
            thoughts_failed=a.thoughts_failed,
            thoughts_processing=a.thoughts_processing,
            thoughts_archived=a.thoughts_archived,
            tasks_open=a.tasks_open,
            tasks_done=a.tasks_done,
            goals_active=a.goals_active,
            goals_achieved=a.goals_achieved,
            ideas_total=a.ideas_total,
            captures_today=a.captures_today,
            by_category=a.by_category,
            by_priority=a.by_priority,
            weekly_activity=[
                DayCountResponse(date=d.date, count=d.count) for d in a.weekly_activity
            ],
        )
