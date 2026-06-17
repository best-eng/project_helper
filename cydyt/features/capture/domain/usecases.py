"""Capture use cases: transcribeAudio (brief section 6)."""

from __future__ import annotations

from cydyt.core.errors import ValidationError

from .storage import StorageRepository
from .transcription_provider import TranscriptionProvider


class TranscribeAudioUseCase:
    """Persist the audio, then transcribe it.

    The optimistic-UI flow in the brief is: client uploads audio, gets a
    transcript, edits it, then calls processThought. We keep the stored audio
    (returning its path) so the resulting thought can reference ``audio_url`` and
    the client can replay/retry.
    """

    def __init__(
        self,
        storage: StorageRepository,
        transcription: TranscriptionProvider,
    ) -> None:
        self._storage = storage
        self._transcription = transcription

    def execute(self, *, user_id: str, audio: bytes, filename: str) -> tuple[str, str]:
        if not audio:
            raise ValidationError("Audio payload is empty")
        filename = (filename or "audio").strip() or "audio"
        audio_url = self._storage.save(user_id, filename, audio)
        # If transcription fails the audio remains stored for retry; error bubbles up.
        text = self._transcription.transcribe(audio, filename)
        return text, audio_url
