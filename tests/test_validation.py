"""Regression tests for data-quality validation and atomic uniqueness."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from cydyt.core.clock import FixedClock
from cydyt.core.errors import ConflictError
from cydyt.features.auth.data.memory_repository import InMemoryAuthRepository
from tests.helpers import register_user


def _make_thought(client, headers, text):
    return client.post(
        "/thoughts", json={"raw_text": text, "source": "text"}, headers=headers
    ).json()


def test_blank_task_title_rejected(client):
    headers, _ = register_user(client)
    task_id = _make_thought(client, headers, "купить молоко")["tasks"][0]["id"]
    response = client.patch(f"/tasks/{task_id}", json={"title": "   "}, headers=headers)
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "validation_error"


def test_blank_goal_title_rejected(client):
    headers, _ = register_user(client)
    goal_id = _make_thought(client, headers, "моя цель — выучить rust")["goals"][0]["id"]
    assert client.patch(f"/goals/{goal_id}", json={"title": ""}, headers=headers).status_code == 400


def test_blank_thought_category_rejected(client):
    headers, _ = register_user(client)
    thought_id = _make_thought(client, headers, "купить молоко")["thought"]["id"]
    assert (
        client.patch(
            f"/thoughts/{thought_id}", json={"category": "  "}, headers=headers
        ).status_code
        == 400
    )


def test_nullable_text_fields_normalize_to_none(client):
    headers, _ = register_user(client)
    bundle = _make_thought(client, headers, "придумать контент для youtube")
    idea_id = bundle["ideas"][0]["id"]
    thought_id = bundle["thought"]["id"]

    # Idea category is nullable: blank -> null (not an error).
    idea = client.patch(f"/ideas/{idea_id}", json={"category": "  "}, headers=headers)
    assert idea.status_code == 200
    assert idea.json()["category"] is None

    # Thought summary is nullable: blank -> null.
    thought = client.patch(f"/thoughts/{thought_id}", json={"summary": "   "}, headers=headers)
    assert thought.status_code == 200
    assert thought.json()["summary"] is None


def test_titles_are_trimmed_on_update(client):
    headers, _ = register_user(client)
    task_id = _make_thought(client, headers, "купить молоко")["tasks"][0]["id"]
    response = client.patch(f"/tasks/{task_id}", json={"title": "  Buy milk  "}, headers=headers)
    assert response.status_code == 200
    assert response.json()["title"] == "Buy milk"


def test_repository_enforces_email_uniqueness_atomically():
    repo = InMemoryAuthRepository(FixedClock(datetime(2026, 6, 17, tzinfo=UTC)))
    repo.create(email="a@e.com", display_name="A", password_hash="h")
    with pytest.raises(ConflictError):
        repo.create(email="a@e.com", display_name="A2", password_hash="h2")
