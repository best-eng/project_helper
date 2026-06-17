"""Analytics: counters, category/priority breakdowns, weekly buckets."""

from __future__ import annotations

from tests.helpers import register_user


def test_counters_and_breakdowns(client):
    headers, _ = register_user(client)
    high = client.post(
        "/thoughts",
        json={"raw_text": "позвонить клиенту срочно", "source": "text"},
        headers=headers,
    ).json()
    client.post("/thoughts", json={"raw_text": "купить молоко", "source": "text"}, headers=headers)

    # Close one task.
    client.patch(f"/tasks/{high['tasks'][0]['id']}", json={"status": "done"}, headers=headers)

    analytics = client.get("/analytics", headers=headers).json()
    assert analytics["thoughts_total"] == 2
    assert analytics["thoughts_processed"] == 2
    assert analytics["thoughts_failed"] == 0
    assert analytics["tasks_open"] == 1
    assert analytics["tasks_done"] == 1
    assert analytics["by_category"] == {"Business": 1, "General": 1}
    assert analytics["by_priority"]["high"] == 1
    assert analytics["by_priority"]["medium"] == 1
    assert analytics["captures_today"] == 2
    assert len(analytics["weekly_activity"]) == 7
    assert analytics["weekly_activity"][-1]["count"] == 2  # today is the last bucket


def test_weekly_activity_buckets_by_day(make_app, clock):
    client, _ = make_app()
    headers, _ = register_user(client)

    client.post(
        "/thoughts", json={"raw_text": "позвонить клиенту", "source": "text"}, headers=headers
    )
    clock.advance(days=1)
    client.post("/thoughts", json={"raw_text": "купить молоко", "source": "text"}, headers=headers)

    analytics = client.get("/analytics", headers=headers).json()
    weekly = analytics["weekly_activity"]
    assert analytics["captures_today"] == 1  # only the day-2 capture is "today"
    assert weekly[-1]["count"] == 1  # today
    assert weekly[-2]["count"] == 1  # yesterday
    assert sum(day["count"] for day in weekly) == 2
