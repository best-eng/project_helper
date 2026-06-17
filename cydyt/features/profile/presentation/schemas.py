"""Profile request schemas (responses reuse auth UserResponse)."""

from __future__ import annotations

from pydantic import BaseModel


class ProfileUpdateRequest(BaseModel):
    model_config = {"extra": "forbid"}
    display_name: str | None = None
    photo_url: str | None = None
    onboarding_completed: bool | None = None
