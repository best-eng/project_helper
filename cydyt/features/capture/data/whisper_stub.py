"""Fallback transcription provider used when no STT vendor is configured.

Speech-to-text cannot be done offline here, so instead of returning misleading
text we fail loudly with an actionable message.
"""

from __future__ import annotations

from cydyt.core.errors import AppError

from ..domain.transcription_provider import TranscriptionProvider


class NotConfiguredTranscriptionProvider(TranscriptionProvider):
    def transcribe(self, audio: bytes, filename: str) -> str:
        raise AppError(
            "Transcription is not configured. Set CYDYT_OPENAI_API_KEY to enable "
            "Whisper, or submit text directly via POST /thoughts.",
            code="transcription_unavailable",
            status_code=503,
        )
