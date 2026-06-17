"""Capture HTTP routes: transcribe audio to text."""

from __future__ import annotations

import base64
import binascii

from fastapi import APIRouter, Depends

from cydyt.core.deps import get_container
from cydyt.core.errors import ValidationError
from cydyt.features.auth.presentation.dependencies import get_current_user_id

from .schemas import TranscribeRequest, TranscribeResponse

router = APIRouter(prefix="/capture", tags=["capture"])


@router.post("/transcribe", response_model=TranscribeResponse)
def transcribe(
    body: TranscribeRequest,
    user_id: str = Depends(get_current_user_id),
    container=Depends(get_container),
):
    try:
        audio = base64.b64decode(body.audio_base64, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ValidationError("audio_base64 is not valid base64") from exc

    text, audio_url = container.transcribe_audio.execute(
        user_id=user_id, audio=audio, filename=body.filename
    )
    return TranscribeResponse(text=text, audio_url=audio_url)
