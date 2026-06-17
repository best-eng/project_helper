"""Auth domain entities."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum


class Plan(StrEnum):
    FREE = "free"
    PRO = "pro"


@dataclass
class User:
    id: str
    email: str
    display_name: str
    created_at: datetime
    photo_url: str | None = None
    plan: Plan = Plan.FREE
    onboarding_completed: bool = False
