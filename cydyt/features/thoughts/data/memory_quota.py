"""In-memory daily quota service (per user, per UTC day)."""

from __future__ import annotations

import threading

from cydyt.core.clock import Clock

from ..domain.quota import QuotaService


class InMemoryQuotaService(QuotaService):
    def __init__(self, clock: Clock) -> None:
        self._clock = clock
        self._lock = threading.Lock()
        self._counts: dict[tuple[str, str], int] = {}

    def _today(self) -> str:
        return self._clock.now().date().isoformat()

    def try_consume(self, user_id: str, daily_limit: int) -> bool:
        if daily_limit <= 0:  # 0 or negative disables the cap
            return True
        with self._lock:
            key = (user_id, self._today())
            current = self._counts.get(key, 0)
            if current >= daily_limit:
                return False
            self._counts[key] = current + 1
            return True

    def usage_today(self, user_id: str) -> int:
        with self._lock:
            return self._counts.get((user_id, self._today()), 0)
