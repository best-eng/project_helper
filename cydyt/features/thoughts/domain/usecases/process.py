"""The processThought pipeline (brief section 6) and its retry sibling."""

from __future__ import annotations

from cydyt.core.clock import Clock
from cydyt.core.errors import (
    AIProcessingError,
    NotFoundError,
    QuotaExceededError,
    ValidationError,
)
from cydyt.core.ids import new_id

from ..ai_provider import AIProvider
from ..entities import (
    AIExtraction,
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
from ..quota import QuotaService
from ..repositories import (
    GoalsRepository,
    IdeasRepository,
    TasksRepository,
    ThoughtsRepository,
)


class _Enricher:
    """Shared AI-enrichment + fan-out write, used by process and reprocess.

    Guarantees the integrity rule from the brief: on AI failure the thought is
    marked ``failed`` and *no* tasks/goals/ideas are written.
    """

    def __init__(
        self,
        thoughts: ThoughtsRepository,
        tasks: TasksRepository,
        goals: GoalsRepository,
        ideas: IdeasRepository,
        ai: AIProvider,
        clock: Clock,
    ) -> None:
        self._thoughts = thoughts
        self._tasks = tasks
        self._goals = goals
        self._ideas = ideas
        self._ai = ai
        self._clock = clock

    def run(self, thought: Thought) -> ThoughtBundle:
        try:
            extraction = self._ai.extract(thought.raw_text, thought.source)
            tasks, goals, ideas = self._materialize(thought, extraction)
        except AIProcessingError:
            # A failed thought must look unprocessed: no stale summary/tags/category
            # from an earlier successful run, and no extracted entities. This matches
            # the brief's "save with status=failed and empty extracted entities" and
            # keeps a reprocess-after-success-that-fails consistent.
            thought.summary = None
            thought.tags = []
            thought.category = "uncategorized"
            thought.priority = Priority.MEDIUM
            thought.status = ThoughtStatus.FAILED
            thought.updated_at = self._clock.now()
            self._thoughts.update(thought)
            return ThoughtBundle(thought=thought)

        # Batch write only after extraction is validated and entities are built,
        # so we never persist partial or contradictory data.
        self._tasks.add_many(tasks)
        self._goals.add_many(goals)
        self._ideas.add_many(ideas)

        thought.summary = extraction.summary
        thought.category = extraction.category
        thought.tags = list(extraction.tags)
        thought.priority = extraction.priority
        thought.status = ThoughtStatus.PROCESSED
        thought.updated_at = self._clock.now()
        self._thoughts.update(thought)
        return ThoughtBundle(thought=thought, tasks=tasks, goals=goals, ideas=ideas)

    def _materialize(
        self, thought: Thought, extraction: AIExtraction
    ) -> tuple[list[Task], list[Goal], list[Idea]]:
        now = self._clock.now()
        # Trim titles and drop any empty ones — never persist a titleless entity,
        # even if a misbehaving AI provider returns one.
        tasks = [
            Task(
                id=new_id(),
                user_id=thought.user_id,
                thought_id=thought.id,
                title=title,
                status=TaskStatus.OPEN,
                priority=t.priority,
                due_date=t.due_date,
                created_at=now,
            )
            for t in extraction.tasks
            if (title := t.title.strip())
        ]
        goals = [
            Goal(
                id=new_id(),
                user_id=thought.user_id,
                thought_id=thought.id,
                title=title,
                status=GoalStatus.ACTIVE,
                created_at=now,
            )
            for g in extraction.goals
            if (title := g.title.strip())
        ]
        ideas = [
            Idea(
                id=new_id(),
                user_id=thought.user_id,
                thought_id=thought.id,
                title=title,
                category=i.category,
                created_at=now,
            )
            for i in extraction.ideas
            if (title := i.title.strip())
        ]
        return tasks, goals, ideas


class ProcessThoughtUseCase:
    def __init__(
        self,
        *,
        thoughts: ThoughtsRepository,
        tasks: TasksRepository,
        goals: GoalsRepository,
        ideas: IdeasRepository,
        ai: AIProvider,
        quota: QuotaService,
        clock: Clock,
        daily_quota: int,
    ) -> None:
        self._thoughts = thoughts
        self._quota = quota
        self._clock = clock
        self._daily_quota = daily_quota
        self._enricher = _Enricher(thoughts, tasks, goals, ideas, ai, clock)

    def execute(
        self,
        *,
        user_id: str,
        raw_text: str,
        source: ThoughtSource,
        audio_url: str | None = None,
    ) -> ThoughtBundle:
        raw_text = (raw_text or "").strip()
        if not raw_text:
            raise ValidationError("rawText must not be empty")
        # Quota guard BEFORE any AI work — protects the OpenAI budget (section 10).
        if not self._quota.try_consume(user_id, self._daily_quota):
            raise QuotaExceededError("Daily processing quota exceeded. Try again tomorrow.")

        now = self._clock.now()
        thought = Thought(
            id=new_id(),
            user_id=user_id,
            raw_text=raw_text,
            category="uncategorized",
            priority=Priority.MEDIUM,
            source=source,
            status=ThoughtStatus.PROCESSING,
            created_at=now,
            updated_at=now,
            audio_url=audio_url,
        )
        # Quick ack: the thought is persisted as "processing" before AI runs.
        self._thoughts.add(thought)
        return self._enricher.run(thought)


class ReprocessThoughtUseCase:
    """Retry enrichment for a thought (typically one with status="failed")."""

    def __init__(
        self,
        *,
        thoughts: ThoughtsRepository,
        tasks: TasksRepository,
        goals: GoalsRepository,
        ideas: IdeasRepository,
        ai: AIProvider,
        quota: QuotaService,
        clock: Clock,
        daily_quota: int,
    ) -> None:
        self._thoughts = thoughts
        self._tasks = tasks
        self._goals = goals
        self._ideas = ideas
        self._quota = quota
        self._clock = clock
        self._daily_quota = daily_quota
        self._enricher = _Enricher(thoughts, tasks, goals, ideas, ai, clock)

    def execute(self, *, user_id: str, thought_id: str) -> ThoughtBundle:
        thought = self._thoughts.get(user_id, thought_id)
        if thought is None:
            raise NotFoundError("Thought not found")
        if not self._quota.try_consume(user_id, self._daily_quota):
            raise QuotaExceededError("Daily processing quota exceeded. Try again tomorrow.")

        # Make retries idempotent: drop entities from any earlier partial run.
        self._tasks.delete_for_thought(user_id, thought_id)
        self._goals.delete_for_thought(user_id, thought_id)
        self._ideas.delete_for_thought(user_id, thought_id)

        thought.status = ThoughtStatus.PROCESSING
        thought.updated_at = self._clock.now()
        self._thoughts.update(thought)
        return self._enricher.run(thought)
