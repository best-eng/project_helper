"""QuotaService interface (domain).

Per-user, per-day cap on `processThought`. Mandatory from day one (brief section
10): without it a client retry loop could burn the OpenAI budget. The interface
lives in domain; the counting strategy is a data-layer detail.
"""

from __future__ import annotations

from abc import ABC, abstractmethod


class QuotaService(ABC):
    @abstractmethod
    def try_consume(self, user_id: str, daily_limit: int) -> bool:
        """Atomically consume one unit if under the limit.

        Returns True if the call is allowed (and counts it), False otherwise.
        """

    @abstractmethod
    def usage_today(self, user_id: str) -> int: ...
