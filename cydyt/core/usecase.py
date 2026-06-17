"""Base use-case marker.

The brief specifies a base ``UseCase<Params, Result>``. In Python we keep the
intent (single public ``execute`` entry point, constructor-injected
dependencies) while allowing idiomatic explicit arguments on ``execute``.
"""

from __future__ import annotations

from abc import ABC, abstractmethod


class UseCase(ABC):
    @abstractmethod
    def execute(self, *args, **kwargs):  # noqa: ANN002, ANN003, ANN201
        ...
