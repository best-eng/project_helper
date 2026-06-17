"""Per-user data isolation.

The Python equivalent of the Firestore security-rules emulator tests the brief
mandates (section 7 / risk table): one user must never be able to read or mutate
another user's thoughts, tasks, goals or ideas.
"""

from __future__ import annotations

from tests.helpers import register_user

FLAGSHIP = "Нужно снять видео про Rust, позвонить клиенту и придумать контент для TikTok"


def _two_users(client):
    alice, _ = register_user(client, email="alice@example.com")
    bob, _ = register_user(client, email="bob@example.com")
    return alice, bob


def test_user_cannot_read_others_thought(client):
    alice, bob = _two_users(client)
    thought_id = client.post(
        "/thoughts", json={"raw_text": FLAGSHIP, "source": "text"}, headers=alice
    ).json()["thought"]["id"]

    assert client.get(f"/thoughts/{thought_id}", headers=bob).status_code == 404
    # Bob's own listing never includes Alice's data.
    assert client.get("/thoughts", headers=bob).json() == []


def test_user_cannot_mutate_or_delete_others_thought(client):
    alice, bob = _two_users(client)
    thought_id = client.post(
        "/thoughts", json={"raw_text": FLAGSHIP, "source": "text"}, headers=alice
    ).json()["thought"]["id"]

    assert (
        client.patch(f"/thoughts/{thought_id}", json={"favorite": True}, headers=bob).status_code
        == 404
    )
    assert client.post(f"/thoughts/{thought_id}/reprocess", headers=bob).status_code == 404
    assert client.delete(f"/thoughts/{thought_id}", headers=bob).status_code == 404

    # Alice's thought is untouched.
    assert (
        client.get(f"/thoughts/{thought_id}", headers=alice).json()["thought"]["favorite"] is False
    )


def test_user_cannot_touch_others_derived_entities(client):
    alice, bob = _two_users(client)
    bundle = client.post(
        "/thoughts", json={"raw_text": FLAGSHIP, "source": "text"}, headers=alice
    ).json()
    task_id = bundle["tasks"][0]["id"]
    idea_id = bundle["ideas"][0]["id"]

    # Bob sees none of it and cannot edit/delete it.
    assert client.get("/tasks", headers=bob).json() == []
    assert client.get("/ideas", headers=bob).json() == []
    assert (
        client.patch(f"/tasks/{task_id}", json={"status": "done"}, headers=bob).status_code == 404
    )
    assert client.delete(f"/tasks/{task_id}", headers=bob).status_code == 404
    assert (
        client.patch(f"/ideas/{idea_id}", json={"title": "hijacked"}, headers=bob).status_code
        == 404
    )

    # Alice still owns an untouched, open task.
    alice_tasks = client.get("/tasks", headers=alice).json()
    assert any(t["id"] == task_id and t["status"] == "open" for t in alice_tasks)
