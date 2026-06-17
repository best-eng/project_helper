"""Profile: settings update, data export, account deletion (cascade)."""

from __future__ import annotations

from tests.helpers import auth_headers, register, register_user

FLAGSHIP = "Нужно снять видео про Rust, позвонить клиенту и придумать контент для TikTok"


def test_update_profile_settings(client):
    headers, _ = register_user(client)
    response = client.patch(
        "/profile", json={"display_name": "Renamed", "onboarding_completed": True}, headers=headers
    )
    assert response.status_code == 200
    body = response.json()
    assert body["display_name"] == "Renamed"
    assert body["onboarding_completed"] is True


def test_export_contains_all_user_data(client):
    headers, _ = register_user(client)
    client.post("/thoughts", json={"raw_text": FLAGSHIP, "source": "text"}, headers=headers)

    export = client.get("/profile/export", headers=headers)
    assert export.status_code == 200
    dump = export.json()
    assert dump["export_version"] == 1
    assert dump["user"]["email"] == "user@example.com"
    assert len(dump["thoughts"]) == 1
    assert len(dump["tasks"]) >= 1
    assert len(dump["ideas"]) >= 1


def test_delete_account_cascades_and_invalidates_token(client):
    token, _ = register(client, email="gone@example.com")
    headers = auth_headers(token)
    client.post("/thoughts", json={"raw_text": FLAGSHIP, "source": "text"}, headers=headers)

    deleted = client.delete("/profile", headers=headers)
    assert deleted.status_code == 200
    counts = deleted.json()["deleted"]
    assert counts["thoughts"] == 1
    assert counts["tasks"] >= 1
    assert counts["ideas"] >= 1

    # Token no longer resolves to a user.
    assert client.get("/auth/me", headers=headers).status_code == 401
    # The email can be reused after deletion.
    assert (
        client.post(
            "/auth/signup",
            json={"email": "gone@example.com", "password": "supersecret", "display_name": "New"},
        ).status_code
        == 201
    )
