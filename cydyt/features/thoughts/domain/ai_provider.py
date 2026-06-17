"""AIProvider interface (domain).

The single seam between Cydyt and any AI vendor. `OpenAIProvider` and
`RuleBasedAIProvider` both live in the data layer; swapping the AI vendor never
touches domain or use-case code (brief section 4).
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from .entities import AIExtraction, ThoughtSource


class AIProvider(ABC):
    @abstractmethod
    def extract(self, raw_text: str, source: ThoughtSource) -> AIExtraction:
        """Turn raw text into a validated AIExtraction.

        Implementations MUST raise ``AIProcessingError`` (never return partial or
        malformed data) when the model output cannot be validated, so the
        pipeline can record ``status="failed"`` without writing partial entities.
        """
