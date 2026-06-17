"""Auth dependency: resolve the authenticated user id from a bearer token.

This is the Python equivalent of Firebase callable `context.auth` — every
protected endpoint depends on it, and every repository call is scoped to the id
it returns.
"""

from __future__ import annotations

from fastapi import Header, Request

from cydyt.core.errors import UnauthorizedError


def get_current_user_id(
    request: Request,
    authorization: str | None = Header(default=None),
) -> str:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise UnauthorizedError("Missing bearer token")
    token = authorization.split(" ", 1)[1].strip()

    container = request.app.state.container
    payload = container.security.decode_access_token(token)
    if payload.get("purpose") == "reset":
        raise UnauthorizedError("Reset tokens cannot be used for access")

    user_id = payload.get("sub")
    if not user_id or container.auth_repository.get_by_id(user_id) is None:
        raise UnauthorizedError("Invalid token subject")
    return user_id
