"""Auth: signup, signin, /me, password reset."""

from __future__ import annotations

from tests.helpers import auth_headers, register


def test_signup_returns_token_and_default_user(client):
    token, user_id = register(client, email="alice@example.com")
    assert token and user_id

    me = client.get("/auth/me", headers=auth_headers(token))
    assert me.status_code == 200
    body = me.json()
    assert body["email"] == "alice@example.com"
    assert body["plan"] == "free"
    assert body["onboarding_completed"] is False


def test_signup_duplicate_email_conflicts(client):
    register(client, email="dup@example.com")
    response = client.post(
        "/auth/signup",
        json={"email": "dup@example.com", "password": "supersecret", "display_name": "X"},
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "conflict"


def test_signup_rejects_short_password_and_bad_email(client):
    short = client.post(
        "/auth/signup",
        json={"email": "ok@example.com", "password": "short", "display_name": "X"},
    )
    assert short.status_code == 400

    bad_email = client.post(
        "/auth/signup",
        json={"email": "not-an-email", "password": "supersecret", "display_name": "X"},
    )
    assert bad_email.status_code == 400


def test_signin_success_and_failure(client):
    register(client, email="bob@example.com", password="supersecret")

    ok = client.post("/auth/signin", json={"email": "bob@example.com", "password": "supersecret"})
    assert ok.status_code == 200
    assert ok.json()["access_token"]

    wrong = client.post("/auth/signin", json={"email": "bob@example.com", "password": "wrongpass"})
    assert wrong.status_code == 401

    unknown = client.post(
        "/auth/signin", json={"email": "ghost@example.com", "password": "supersecret"}
    )
    assert unknown.status_code == 401


def test_me_requires_valid_bearer_token(client):
    assert client.get("/auth/me").status_code == 401
    assert client.get("/auth/me", headers=auth_headers("garbage.token.here")).status_code == 401


def test_password_reset_flow(client):
    register(client, email="carol@example.com", password="oldpassword1")

    requested = client.post("/auth/password-reset", json={"email": "carol@example.com"})
    assert requested.status_code == 200
    reset_token = requested.json()["reset_token"]  # exposed in non-production

    # A reset token must not work as an access token.
    assert client.get("/auth/me", headers=auth_headers(reset_token)).status_code == 401

    confirmed = client.post(
        "/auth/password-reset/confirm",
        json={"token": reset_token, "new_password": "newpassword1"},
    )
    assert confirmed.status_code == 200

    assert (
        client.post(
            "/auth/signin", json={"email": "carol@example.com", "password": "oldpassword1"}
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/auth/signin", json={"email": "carol@example.com", "password": "newpassword1"}
        ).status_code
        == 200
    )


def test_password_reset_does_not_leak_account_existence(client):
    response = client.post("/auth/password-reset", json={"email": "nobody@example.com"})
    assert response.status_code == 200
    assert "reset_token" not in response.json()
