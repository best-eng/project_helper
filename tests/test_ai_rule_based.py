"""Unit tests for the offline rule-based AIProvider."""

from __future__ import annotations

import pytest

from cydyt.features.thoughts.data.ai_rule_based import RuleBasedAIProvider
from cydyt.features.thoughts.domain.entities import Priority, ThoughtSource

FLAGSHIP = "Нужно снять видео про Rust, позвонить клиенту и придумать контент для TikTok"


@pytest.fixture
def provider() -> RuleBasedAIProvider:
    return RuleBasedAIProvider()


def test_flagship_extraction(provider):
    result = provider.extract(FLAGSHIP, ThoughtSource.TEXT)
    assert result.category == "Business"
    assert result.summary
    assert result.tags
    assert any("клиент" in t.title.lower() for t in result.tasks)
    assert len(result.ideas) >= 1


def test_priority_detection(provider):
    assert (
        provider.extract("позвонить клиенту срочно", ThoughtSource.TEXT).priority == Priority.HIGH
    )
    assert provider.extract("сделать это!", ThoughtSource.TEXT).priority == Priority.HIGH
    assert (
        provider.extract("когда-нибудь прочитать книгу", ThoughtSource.TEXT).priority
        == Priority.LOW
    )
    assert provider.extract("позвонить клиенту", ThoughtSource.TEXT).priority == Priority.MEDIUM


def test_pure_task_has_no_ideas_or_goals(provider):
    result = provider.extract("купить молоко", ThoughtSource.TEXT)
    assert len(result.tasks) == 1
    assert result.goals == []
    assert result.ideas == []


def test_goal_detection(provider):
    result = provider.extract("моя цель — выучить Rust", ThoughtSource.TEXT)
    assert len(result.goals) == 1
    assert result.category == "Learning"


def test_idea_inherits_thought_category(provider):
    result = provider.extract("придумать контент для youtube", ThoughtSource.TEXT)
    assert len(result.ideas) == 1
    assert result.ideas[0].category == "Content"
