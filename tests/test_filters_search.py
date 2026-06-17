"""Listing, filtering, search, archive/favorite, task status filters."""

from __future__ import annotations

from tests.helpers import register_user


def _capture(client, headers, text):
    return client.post(
        "/thoughts", json={"raw_text": text, "source": "text"}, headers=headers
    ).json()


def test_thought_filters_and_search(client):
    headers, _ = register_user(client)
    t1 = _capture(client, headers, "позвонить клиенту срочно")  # Business, high
    t2 = _capture(client, headers, "снять видео для youtube")  # Content
    t3 = _capture(client, headers, "купить молоко")  # General, medium

    assert len(client.get("/thoughts", headers=headers).json()) == 3

    business = client.get("/thoughts", params={"category": "Business"}, headers=headers).json()
    assert [t["id"] for t in business] == [t1["thought"]["id"]]

    high = client.get("/thoughts", params={"priority": "high"}, headers=headers).json()
    assert [t["id"] for t in high] == [t1["thought"]["id"]]

    found = client.get("/thoughts", params={"q": "молоко"}, headers=headers).json()
    assert [t["id"] for t in found] == [t3["thought"]["id"]]

    # content thought exists too (sanity on category detection)
    content = client.get("/thoughts", params={"category": "Content"}, headers=headers).json()
    assert [t["id"] for t in content] == [t2["thought"]["id"]]


def test_archive_and_favorite_filters(client):
    headers, _ = register_user(client)
    keep = _capture(client, headers, "позвонить клиенту")
    archive_me = _capture(client, headers, "купить молоко")

    client.patch(f"/thoughts/{keep['thought']['id']}", json={"favorite": True}, headers=headers)
    client.patch(
        f"/thoughts/{archive_me['thought']['id']}", json={"archived": True}, headers=headers
    )

    # Default listing hides archived.
    default = client.get("/thoughts", headers=headers).json()
    assert [t["id"] for t in default] == [keep["thought"]["id"]]

    archived = client.get("/thoughts", params={"archived": "true"}, headers=headers).json()
    assert [t["id"] for t in archived] == [archive_me["thought"]["id"]]

    favorites = client.get("/thoughts", params={"favorite": "true"}, headers=headers).json()
    assert [t["id"] for t in favorites] == [keep["thought"]["id"]]


def test_task_status_and_priority_filters(client):
    headers, _ = register_user(client)
    high_task = _capture(client, headers, "позвонить клиенту срочно")["tasks"][0]
    normal_task = _capture(client, headers, "купить молоко")["tasks"][0]

    assert len(client.get("/tasks", headers=headers).json()) == 2

    client.patch(f"/tasks/{normal_task['id']}", json={"status": "done"}, headers=headers)

    open_tasks = client.get("/tasks", params={"status": "open"}, headers=headers).json()
    assert [t["id"] for t in open_tasks] == [high_task["id"]]

    done_tasks = client.get("/tasks", params={"status": "done"}, headers=headers).json()
    assert [t["id"] for t in done_tasks] == [normal_task["id"]]

    high = client.get("/tasks", params={"priority": "high"}, headers=headers).json()
    assert [t["id"] for t in high] == [high_task["id"]]
