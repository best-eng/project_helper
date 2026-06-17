"""Offline, dependency-free AIProvider.

A deterministic heuristic implementation so Cydyt runs and is testable without
any API key. It is intentionally simple — the real intelligence is
:class:`OpenAIProvider`; this one keeps the product functional in dev/CI and
demonstrates that the AI vendor is just a swappable detail behind the interface.
"""

from __future__ import annotations

import re

from ..domain.ai_provider import AIProvider
from ..domain.entities import (
    AIExtraction,
    ExtractedGoal,
    ExtractedIdea,
    ExtractedTask,
    Priority,
    ThoughtSource,
)

_SPLIT_RE = re.compile(
    r"[\n.!?;]+|,|\s+и\s+|\s+and\s+|\s+затем\s+|\s+потом\s+|\s+также\s+|\s+plus\s+",
    flags=re.IGNORECASE,
)

_GOAL_KW = (
    "цель",
    "хочу стать",
    "мечта",
    "достичь",
    "рост",
    "запустить",
    "научиться",
    "вырасти",
    "goal",
    "achieve",
    "become",
    "launch",
    "grow",
)
_IDEA_KW = (
    "идея",
    "идею",
    "придумать",
    "контент",
    "видео про",
    "видео о",
    "снять видео",
    "статья",
    "блог",
    "пост про",
    "tiktok",
    "youtube",
    "reels",
    "инстаграм",
    "idea",
    "concept",
    "content",
    "what if",
    "blog post",
)
_TASK_KW = (
    "позвонить",
    "позвони",
    "написать",
    "напиши",
    "сделать",
    "сделай",
    "купить",
    "купи",
    "отправить",
    "отправь",
    "встретиться",
    "подготовить",
    "проверить",
    "исправить",
    "заказать",
    "оплатить",
    "назначить",
    "надо",
    "нужно",
    "задача",
    "call",
    "write",
    "make",
    "buy",
    "send",
    "meet",
    "prepare",
    "check",
    "fix",
    "order",
    "pay",
    "schedule",
    "need to",
    "must",
    "task",
    "finish",
    "review",
    "email",
)

_HIGH_KW = (
    "срочно",
    "важно",
    "немедленно",
    "сегодня",
    "дедлайн",
    "asap",
    "urgent",
    "today",
    "critical",
    "deadline",
)
_LOW_KW = (
    "когда-нибудь",
    "не срочно",
    "потом",
    "someday",
    "maybe",
    "может быть",
    "low priority",
)

# Ordered: first matching family wins for the thought's category label.
_CATEGORY_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "Business",
        (
            "клиент",
            "продаж",
            "сделк",
            "выручк",
            "инвест",
            "бизнес",
            "client",
            "sales",
            "deal",
            "revenue",
            "startup",
            "customer",
        ),
    ),
    (
        "Content",
        (
            "tiktok",
            "youtube",
            "видео",
            "контент",
            "блог",
            "пост",
            "reels",
            "инстаграм",
            "content",
            "video",
            "blog",
            "instagram",
        ),
    ),
    (
        "Learning",
        (
            "rust",
            "изучить",
            "выучить",
            "научиться",
            "курс",
            "книга",
            "learn",
            "study",
            "course",
            "book",
        ),
    ),
    ("Health", ("здоровье", "врач", "спорт", "трениров", "health", "doctor", "gym", "workout")),
    ("Personal", ("семья", "друзья", "family", "friend", "home", "личн")),
)

_TOPIC_TAGS = (
    "rust",
    "tiktok",
    "youtube",
    "instagram",
    "python",
    "client",
    "sales",
    "video",
    "health",
    "gym",
    "контент",
    "видео",
    "клиент",
)

_LEADING_FILLER = (
    "мне нужно",
    "нужно",
    "надо",
    "я хочу",
    "хочу",
    "please",
    "todo",
    "to do",
)


def _has_any(text: str, keywords) -> bool:
    return any(kw in text for kw in keywords)


def _clean_title(clause: str) -> str:
    title = clause.strip(" \t-*•").strip()
    lowered = title.lower()
    for filler in _LEADING_FILLER:
        if lowered.startswith(filler):
            title = title[len(filler) :].strip(" :,-")
            break
    title = re.sub(r"\s+", " ", title).strip()
    if title:
        title = title[0].upper() + title[1:]
    return title


class RuleBasedAIProvider(AIProvider):
    def extract(self, raw_text: str, source: ThoughtSource) -> AIExtraction:
        text = (raw_text or "").strip()
        lowered = text.lower()

        priority = self._detect_priority(lowered)
        category = self._detect_category(lowered)

        tasks: list[ExtractedTask] = []
        goals: list[ExtractedGoal] = []
        ideas: list[ExtractedIdea] = []
        seen: set[tuple[str, str]] = set()

        for clause in self._clauses(text):
            cl = clause.lower()
            title = _clean_title(clause)
            if not title:
                continue
            kind = self._classify(cl)
            key = (kind, title.lower())
            if key in seen:
                continue
            seen.add(key)
            if kind == "idea":
                ideas.append(ExtractedIdea(title=title, category=category))
            elif kind == "goal":
                goals.append(ExtractedGoal(title=title))
            elif kind == "task":
                tasks.append(ExtractedTask(title=title, priority=priority))

        return AIExtraction(
            summary=self._summary(text),
            category=category,
            priority=priority,
            tags=self._tags(lowered, category),
            tasks=tasks,
            goals=goals,
            ideas=ideas,
        )

    @staticmethod
    def _clauses(text: str) -> list[str]:
        return [c.strip() for c in _SPLIT_RE.split(text) if c and len(c.strip()) >= 2]

    @staticmethod
    def _classify(clause: str) -> str:
        # Precedence: idea > goal > task. "снять видео про Rust" is an idea even
        # though "снять" looks task-like.
        if _has_any(clause, _IDEA_KW):
            return "idea"
        if _has_any(clause, _GOAL_KW):
            return "goal"
        if _has_any(clause, _TASK_KW):
            return "task"
        return "note"

    @staticmethod
    def _detect_priority(lowered: str) -> Priority:
        if "!" in lowered or _has_any(lowered, _HIGH_KW):
            return Priority.HIGH
        if _has_any(lowered, _LOW_KW):
            return Priority.LOW
        return Priority.MEDIUM

    @staticmethod
    def _detect_category(lowered: str) -> str:
        for label, keywords in _CATEGORY_RULES:
            if _has_any(lowered, keywords):
                return label
        return "General"

    @staticmethod
    def _summary(text: str) -> str:
        one_line = re.sub(r"\s+", " ", text).strip()
        if len(one_line) > 160:
            one_line = one_line[:159].rstrip() + "…"
        return one_line

    @staticmethod
    def _tags(lowered: str, category: str) -> list[str]:
        tags: list[str] = [category.lower()]
        tags.extend(re.findall(r"#(\w+)", lowered))
        tags.extend(topic for topic in _TOPIC_TAGS if topic in lowered)
        result: list[str] = []
        for tag in tags:
            if tag and tag not in result:
                result.append(tag)
        return result[:6]
