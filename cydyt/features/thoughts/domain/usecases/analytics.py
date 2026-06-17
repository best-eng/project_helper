"""Analytics use case: counters + last-7-days capture activity."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import timedelta

from cydyt.core.clock import Clock

from ..entities import GoalStatus, TaskStatus, ThoughtStatus
from ..repositories import (
    GoalsRepository,
    IdeasRepository,
    TasksRepository,
    ThoughtsRepository,
)


@dataclass
class DayCount:
    date: str
    count: int


@dataclass
class Analytics:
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
    by_category: dict[str, int] = field(default_factory=dict)
    by_priority: dict[str, int] = field(default_factory=dict)
    weekly_activity: list[DayCount] = field(default_factory=list)


class GetAnalyticsUseCase:
    def __init__(
        self,
        thoughts: ThoughtsRepository,
        tasks: TasksRepository,
        goals: GoalsRepository,
        ideas: IdeasRepository,
        clock: Clock,
    ) -> None:
        self._thoughts = thoughts
        self._tasks = tasks
        self._goals = goals
        self._ideas = ideas
        self._clock = clock

    def execute(self, user_id: str) -> Analytics:
        thoughts = self._thoughts.list_all(user_id)
        tasks = self._tasks.list_all(user_id)
        goals = self._goals.list_all(user_id)
        ideas = self._ideas.list_all(user_id)

        by_category: dict[str, int] = {}
        by_priority: dict[str, int] = {}
        for thought in thoughts:
            by_category[thought.category] = by_category.get(thought.category, 0) + 1
            by_priority[thought.priority.value] = by_priority.get(thought.priority.value, 0) + 1

        today = self._clock.now().date()
        days = [today - timedelta(days=offset) for offset in range(6, -1, -1)]
        counts = {day.isoformat(): 0 for day in days}
        for thought in thoughts:
            key = thought.created_at.date().isoformat()
            if key in counts:
                counts[key] += 1
        weekly = [DayCount(date=day.isoformat(), count=counts[day.isoformat()]) for day in days]

        return Analytics(
            thoughts_total=len(thoughts),
            thoughts_processed=sum(1 for t in thoughts if t.status == ThoughtStatus.PROCESSED),
            thoughts_failed=sum(1 for t in thoughts if t.status == ThoughtStatus.FAILED),
            thoughts_processing=sum(1 for t in thoughts if t.status == ThoughtStatus.PROCESSING),
            thoughts_archived=sum(1 for t in thoughts if t.archived),
            tasks_open=sum(1 for t in tasks if t.status == TaskStatus.OPEN),
            tasks_done=sum(1 for t in tasks if t.status == TaskStatus.DONE),
            goals_active=sum(1 for g in goals if g.status == GoalStatus.ACTIVE),
            goals_achieved=sum(1 for g in goals if g.status == GoalStatus.ACHIEVED),
            ideas_total=len(ideas),
            captures_today=counts.get(today.isoformat(), 0),
            by_category=by_category,
            by_priority=by_priority,
            weekly_activity=weekly,
        )
