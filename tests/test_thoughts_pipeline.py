"""processThought pipeline: extraction, status lifecycle, failure handling, retry."""

from __future__ import annotations

from tests.helpers import (
    AlwaysFailingAIProvider,
    SucceedThenFailAIProvider,
    ToggleAIProvider,
    register_user,
)

FLAGSHIP = "Нужно снять видео про Rust, позвонить клиенту и придумать контент для TikTok"


def test_process_thought_extracts_structured_entities(client):
    headers, _ = register_user(client)
    response = client.post(
        "/thoughts", json={"raw_text": FLAGSHIP, "source": "text"}, headers=headers
    )
    assert response.status_code == 201

    bundle = response.json()
    assert bundle["thought"]["status"] == "processed"
    assert bundle["thought"]["category"] == "Business"
    # "позвонить клиенту" -> task; the two video/content clauses -> ideas
    task_titles = [t["title"] for t in bundle["tasks"]]
    assert any("клиент" in title.lower() for title in task_titles)
    assert len(bundle["ideas"]) >= 1
    assert bundle["thought"]["tags"]


def test_thought_and_entities_are_persisted_and_linked(client):
    headers, _ = register_user(client)
    created = client.post(
        "/thoughts", json={"raw_text": "позвонить клиенту", "source": "text"}, headers=headers
    ).json()
    thought_id = created["thought"]["id"]

    detail = client.get(f"/thoughts/{thought_id}", headers=headers)
    assert detail.status_code == 200
    body = detail.json()
    assert body["thought"]["id"] == thought_id
    assert len(body["tasks"]) == len(created["tasks"]) >= 1
    assert all(task["thought_id"] == thought_id for task in body["tasks"])

    # The extracted task is also reachable via the cross-thought tasks endpoint.
    listed = client.get("/tasks", headers=headers).json()
    assert any(t["id"] == body["tasks"][0]["id"] for t in listed)


def test_empty_raw_text_is_rejected(client):
    headers, _ = register_user(client)
    # Empty string is caught by the schema (min_length) -> 422.
    empty = client.post("/thoughts", json={"raw_text": "", "source": "text"}, headers=headers)
    assert empty.status_code == 422
    # Whitespace-only passes the schema but is rejected by the use case -> 400.
    blank = client.post("/thoughts", json={"raw_text": "   ", "source": "text"}, headers=headers)
    assert blank.status_code == 400


def test_ai_failure_marks_thought_failed_without_partial_writes(make_app):
    client, _ = make_app(ai_provider=AlwaysFailingAIProvider())
    headers, _ = register_user(client)

    response = client.post(
        "/thoughts", json={"raw_text": FLAGSHIP, "source": "text"}, headers=headers
    )
    assert response.status_code == 201
    bundle = response.json()
    assert bundle["thought"]["status"] == "failed"
    # Integrity rule: no tasks/goals/ideas written on failure.
    assert bundle["tasks"] == []
    assert bundle["goals"] == []
    assert bundle["ideas"] == []
    assert client.get("/tasks", headers=headers).json() == []


def test_reprocess_recovers_a_failed_thought(make_app):
    toggle = ToggleAIProvider()
    client, _ = make_app(ai_provider=toggle)
    headers, _ = register_user(client)

    failed = client.post(
        "/thoughts", json={"raw_text": "позвонить клиенту", "source": "text"}, headers=headers
    ).json()
    assert failed["thought"]["status"] == "failed"
    thought_id = failed["thought"]["id"]

    toggle.fail = False
    retried = client.post(f"/thoughts/{thought_id}/reprocess", headers=headers)
    assert retried.status_code == 200
    body = retried.json()
    assert body["thought"]["status"] == "processed"
    assert len(body["tasks"]) >= 1


def test_failed_reprocess_clears_stale_enrichment(make_app):
    # Regression: a thought processed successfully, then a failing reprocess must
    # leave it as a clean "failed" thought — no stale summary/category/tags and no
    # extracted entities (brief: "failed with empty extracted entities").
    client, _ = make_app(ai_provider=SucceedThenFailAIProvider())
    headers, _ = register_user(client)

    created = client.post(
        "/thoughts",
        json={"raw_text": "позвонить клиенту срочно", "source": "text"},
        headers=headers,
    ).json()
    assert created["thought"]["status"] == "processed"
    assert created["thought"]["summary"]
    thought_id = created["thought"]["id"]

    failed = client.post(f"/thoughts/{thought_id}/reprocess", headers=headers).json()
    thought = failed["thought"]
    assert thought["status"] == "failed"
    assert thought["summary"] is None
    assert thought["tags"] == []
    assert thought["category"] == "uncategorized"
    assert thought["priority"] == "medium"
    assert failed["tasks"] == []
    assert client.get("/tasks", headers=headers).json() == []


def test_update_thought_rejects_unknown_field(client):
    headers, owner_id = register_user(client)
    thought_id = client.post(
        "/thoughts", json={"raw_text": "позвонить клиенту", "source": "text"}, headers=headers
    ).json()["thought"]["id"]

    # Ownership-changing / unknown fields are rejected outright (extra="forbid").
    response = client.patch(
        f"/thoughts/{thought_id}", json={"user_id": "someone-else"}, headers=headers
    )
    assert response.status_code == 422

    # And ownership is unchanged.
    after = client.get(f"/thoughts/{thought_id}", headers=headers).json()
    assert after["thought"]["user_id"] == owner_id


def test_delete_thought_cascades_to_derived_entities(client):
    headers, _ = register_user(client)
    bundle = client.post(
        "/thoughts", json={"raw_text": FLAGSHIP, "source": "text"}, headers=headers
    ).json()
    thought_id = bundle["thought"]["id"]
    assert client.get("/tasks", headers=headers).json()  # there is at least one task

    assert client.delete(f"/thoughts/{thought_id}", headers=headers).status_code == 204
    assert client.get(f"/thoughts/{thought_id}", headers=headers).status_code == 404
    assert client.get("/tasks", headers=headers).json() == []
    assert client.get("/ideas", headers=headers).json() == []
