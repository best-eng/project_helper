"""OpenAI Whisper TranscriptionProvider. Runs only when an API key is set."""

from __future__ import annotations

import httpx

from cydyt.core.config import Settings
from cydyt.core.errors import AppError

from ..domain.transcription_provider import TranscriptionProvider


class OpenAIWhisperProvider(TranscriptionProvider):
    def __init__(self, settings: Settings, http_client: httpx.Client | None = None) -> None:
        if not settings.openai_api_key:
            raise ValueError("OpenAI API key is required for OpenAIWhisperProvider")
        self._settings = settings
        self._client = http_client or httpx.Client(
            base_url=settings.openai_base_url,
            timeout=settings.openai_timeout_seconds,
        )

    def transcribe(self, audio: bytes, filename: str) -> str:
        try:
            response = self._client.post(
                "/audio/transcriptions",
                headers={"Authorization": f"Bearer {self._settings.openai_api_key}"},
                files={"file": (filename, audio, "application/octet-stream")},
                data={"model": self._settings.whisper_model},
            )
            response.raise_for_status()
            return response.json()["text"]
        except (httpx.HTTPError, KeyError, ValueError) as exc:
            raise AppError(
                f"Transcription failed: {exc}",
                code="transcription_failed",
                status_code=502,
            ) from exc
