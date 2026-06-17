"""OpenAI-backed AIProvider.

Implements the brief's AI failure mitigation: a strict schema described to the
model, then *server-side* validation (pydantic) before anything is returned. Any
malformed or partial output raises ``AIProcessingError`` so the pipeline records
``status="failed"`` instead of writing partial entities.

Network call is via httpx; nothing here runs unless an API key is configured.
"""

from __future__ import annotations

import json
from datetime import datetime

import httpx
from pydantic import BaseModel, Field
from pydantic import ValidationError as PydanticValidationError

from cydyt.core.config import Settings
from cydyt.core.errors import AIProcessingError

from ..domain.ai_provider import AIProvider
from ..domain.entities import (
    AIExtraction,
    ExtractedGoal,
    ExtractedIdea,
    ExtractedTask,
    Priority,
    ThoughtSource,
)

_SYSTEM_PROMPT = (
    "You are Cydyt's extraction engine. The user dumps raw, unstructured thoughts "
    "(voice or text). Turn them into structured entities. Respond with ONLY a JSON "
    "object, no prose, matching exactly this schema:\n"
    '{"summary": string, "category": string, '
    '"priority": "low"|"medium"|"high", "tags": [string], '
    '"tasks": [{"title": string, "priority": "low"|"medium"|"high", '
    '"due_date": string|null}], '
    '"goals": [{"title": string}], '
    '"ideas": [{"title": string, "category": string|null}]}\n'
    "Rules: be concise; never invent facts; due_date must be ISO-8601 or null; "
    "use [] when a list has no items; summary is one short sentence."
)


class _TaskModel(BaseModel):
    model_config = {"extra": "forbid"}
    title: str
    priority: Priority = Priority.MEDIUM
    due_date: datetime | None = None


class _GoalModel(BaseModel):
    model_config = {"extra": "forbid"}
    title: str


class _IdeaModel(BaseModel):
    model_config = {"extra": "forbid"}
    title: str
    category: str | None = None


class _ExtractionModel(BaseModel):
    model_config = {"extra": "forbid"}
    summary: str
    category: str
    priority: Priority
    tags: list[str] = Field(default_factory=list)
    tasks: list[_TaskModel] = Field(default_factory=list)
    goals: list[_GoalModel] = Field(default_factory=list)
    ideas: list[_IdeaModel] = Field(default_factory=list)


class OpenAIProvider(AIProvider):
    def __init__(self, settings: Settings, http_client: httpx.Client | None = None) -> None:
        if not settings.openai_api_key:
            raise ValueError("OpenAI API key is required for OpenAIProvider")
        self._settings = settings
        self._client = http_client or httpx.Client(
            base_url=settings.openai_base_url,
            timeout=settings.openai_timeout_seconds,
        )

    def extract(self, raw_text: str, source: ThoughtSource) -> AIExtraction:
        content = self._call_model(raw_text, source)
        try:
            parsed = _ExtractionModel.model_validate(json.loads(content))
        except (json.JSONDecodeError, PydanticValidationError) as exc:
            raise AIProcessingError("OpenAI returned invalid or partial JSON") from exc
        return self._to_extraction(parsed)

    def _call_model(self, raw_text: str, source: ThoughtSource) -> str:
        try:
            response = self._client.post(
                "/chat/completions",
                headers={"Authorization": f"Bearer {self._settings.openai_api_key}"},
                json={
                    "model": self._settings.openai_model,
                    "temperature": 0.2,
                    "response_format": {"type": "json_object"},
                    "messages": [
                        {"role": "system", "content": _SYSTEM_PROMPT},
                        {
                            "role": "user",
                            "content": f"Source: {source.value}\n\n{raw_text}",
                        },
                    ],
                },
            )
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]
        except (httpx.HTTPError, KeyError, ValueError) as exc:
            raise AIProcessingError(f"OpenAI request failed: {exc}") from exc

    @staticmethod
    def _to_extraction(parsed: _ExtractionModel) -> AIExtraction:
        return AIExtraction(
            summary=parsed.summary,
            category=parsed.category,
            priority=parsed.priority,
            tags=list(parsed.tags),
            tasks=[
                ExtractedTask(title=t.title, priority=t.priority, due_date=t.due_date)
                for t in parsed.tasks
            ],
            goals=[ExtractedGoal(title=g.title) for g in parsed.goals],
            ideas=[ExtractedIdea(title=i.title, category=i.category) for i in parsed.ideas],
        )
