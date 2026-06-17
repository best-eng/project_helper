"""Auth use cases.

Pure orchestration over the AuthRepository + Security service. No FastAPI or
storage detail leaks in here.
"""

from __future__ import annotations

import re

from cydyt.core.clock import Clock
from cydyt.core.errors import ConflictError, UnauthorizedError, ValidationError
from cydyt.core.security import Security

from .entities import User
from .repository import AuthRepository

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_RESET_PURPOSE = "reset"


def _normalize_email(email: str) -> str:
    email = (email or "").strip().lower()
    if not _EMAIL_RE.match(email):
        raise ValidationError("Invalid email address")
    return email


class SignUpUseCase:
    def __init__(
        self,
        repository: AuthRepository,
        security: Security,
        clock: Clock,
        *,
        min_password_length: int,
    ) -> None:
        self._repository = repository
        self._security = security
        self._clock = clock
        self._min_password_length = min_password_length

    def execute(self, *, email: str, password: str, display_name: str) -> tuple[User, str]:
        email = _normalize_email(email)
        if len(password or "") < self._min_password_length:
            raise ValidationError(
                f"Password must be at least {self._min_password_length} characters"
            )
        display_name = (display_name or "").strip() or email.split("@", 1)[0]
        if self._repository.get_by_email(email) is not None:
            raise ConflictError("Email is already registered")

        user = self._repository.create(
            email=email,
            display_name=display_name,
            password_hash=self._security.hash_password(password),
        )
        token = self._security.create_access_token(user.id)
        return user, token


class SignInUseCase:
    def __init__(self, repository: AuthRepository, security: Security) -> None:
        self._repository = repository
        self._security = security

    def execute(self, *, email: str, password: str) -> tuple[User, str]:
        email = _normalize_email(email)
        user = self._repository.get_by_email(email)
        invalid = UnauthorizedError("Invalid email or password")
        if user is None:
            raise invalid
        stored = self._repository.get_password_hash(user.id)
        if not stored or not self._security.verify_password(password, stored):
            raise invalid
        return user, self._security.create_access_token(user.id)


class GetCurrentUserUseCase:
    def __init__(self, repository: AuthRepository) -> None:
        self._repository = repository

    def execute(self, user_id: str) -> User:
        user = self._repository.get_by_id(user_id)
        if user is None:
            raise UnauthorizedError("User no longer exists")
        return user


class RequestPasswordResetUseCase:
    """Issue a short-lived, stateless reset token.

    Always succeeds from the caller's perspective (no account enumeration); the
    token is only produced when the account actually exists.
    """

    def __init__(self, repository: AuthRepository, security: Security) -> None:
        self._repository = repository
        self._security = security

    def execute(self, email: str) -> str | None:
        email = _normalize_email(email)
        user = self._repository.get_by_email(email)
        if user is None:
            return None
        return self._security.create_access_token(user.id, extra={"purpose": _RESET_PURPOSE})


class ResetPasswordUseCase:
    def __init__(
        self,
        repository: AuthRepository,
        security: Security,
        *,
        min_password_length: int,
    ) -> None:
        self._repository = repository
        self._security = security
        self._min_password_length = min_password_length

    def execute(self, *, token: str, new_password: str) -> None:
        if len(new_password or "") < self._min_password_length:
            raise ValidationError(
                f"Password must be at least {self._min_password_length} characters"
            )
        payload = self._security.decode_access_token(token)
        if payload.get("purpose") != _RESET_PURPOSE:
            raise UnauthorizedError("Invalid reset token")
        user_id = payload.get("sub")
        if not user_id or self._repository.get_by_id(user_id) is None:
            raise UnauthorizedError("Invalid reset token")
        self._repository.set_password_hash(user_id, self._security.hash_password(new_password))


__all__ = [
    "SignUpUseCase",
    "SignInUseCase",
    "GetCurrentUserUseCase",
    "RequestPasswordResetUseCase",
    "ResetPasswordUseCase",
]
