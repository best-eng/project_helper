"""TranscriptionProvider interface (domain) — the Whisper seam.

Like AIProvider, the transcription vendor is hidden behind this interface so it
can be swapped without touching use cases.
"""

from __future__ import annotations

from abc import ABC, abstractmethod


class TranscriptionProvider(ABC):
    @abstractmethod
    def transcribe(self, audio: bytes, filename: str) -> str:
        """Return the transcript for an audio payload.

        Implementations raise an ``AppError`` on failure or when unavailable.
        """
