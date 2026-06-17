"""Identifier generation, isolated so it can be swapped/seeded in tests."""

from __future__ import annotations

import uuid


def new_id() -> str:
    return uuid.uuid4().hex
