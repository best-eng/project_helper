"""Auth request/response schemas (presentation layer)."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from ..domain.entities import Plan, User


class SignUpRequest(BaseModel):
    email: str
    password: str = Field(min_length=1)
    display_name: str = ""


class SignInRequest(BaseModel):
    email: str
    password: str


class PasswordResetRequest(BaseModel):
    email: str


class PasswordResetConfirm(BaseModel):
    token: str
    new_password: str = Field(min_length=1)


class UserResponse(BaseModel):
    id: str
    email: str
    display_name: str
    photo_url: str | None
    plan: Plan
    onboarding_completed: bool
    created_at: datetime

    @classmethod
    def from_entity(cls, user: User) -> UserResponse:
        return cls(
            id=user.id,
            email=user.email,
            display_name=user.display_name,
            photo_url=user.photo_url,
            plan=user.plan,
            onboarding_completed=user.onboarding_completed,
            created_at=user.created_at,
        )


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
