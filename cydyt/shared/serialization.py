"""Convert domain dataclasses to JSON-able primitives (used by data export).

Kept framework-agnostic so the domain/use-case layers don't depend on FastAPI's
encoder.
"""

from __future__ import annotations

import dataclasses
import datetime
import enum
from typing import Any


def to_jsonable(value: Any) -> Any:
    if isinstance(value, enum.Enum):
        return value.value
    if isinstance(value, (datetime.datetime, datetime.date)):
        return value.isoformat()
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return {
            field.name: to_jsonable(getattr(value, field.name))
            for field in dataclasses.fields(value)
        }
    if isinstance(value, (list, tuple)):
        return [to_jsonable(item) for item in value]
    if isinstance(value, dict):
        return {key: to_jsonable(item) for key, item in value.items()}
    return value
