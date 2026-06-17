"""Daily quota guard on processThought (brief section 10)."""

from __future__ import annotations

from tests.helpers import register_user

PAYLOAD = {"raw_text": "позвонить клиенту", "source": "text"}


def test_quota_blocks_after_daily_limit(make_app):
    client, _ = make_app(settings_overrides={"daily_quota": 3})
    headers, _ = register_user(client)

    for _ in range(3):
        assert client.post("/thoughts", json=PAYLOAD, headers=headers).status_code == 201

    blocked = client.post("/thoughts", json=PAYLOAD, headers=headers)
    assert blocked.status_code == 429
    assert blocked.json()["error"]["code"] == "quota_exceeded"


def test_quota_resets_the_next_day(make_app, clock):
    client, _ = make_app(settings_overrides={"daily_quota": 1})
    headers, _ = register_user(client)

    assert client.post("/thoughts", json=PAYLOAD, headers=headers).status_code == 201
    assert client.post("/thoughts", json=PAYLOAD, headers=headers).status_code == 429

    clock.advance(days=1)
    assert client.post("/thoughts", json=PAYLOAD, headers=headers).status_code == 201


def test_quota_is_per_user(make_app):
    client, _ = make_app(settings_overrides={"daily_quota": 1})
    alice, _ = register_user(client, email="alice@example.com")
    bob, _ = register_user(client, email="bob@example.com")

    assert client.post("/thoughts", json=PAYLOAD, headers=alice).status_code == 201
    assert client.post("/thoughts", json=PAYLOAD, headers=alice).status_code == 429
    # Bob has his own budget.
    assert client.post("/thoughts", json=PAYLOAD, headers=bob).status_code == 201
