"""Capture request/response schemas."""

from __future__ import annotations

from pydantic import BaseModel, Field


class TranscribeRequest(BaseModel):
    # base64 keeps the endpoint JSON-only (no multipart dependency). For large
    # files a production build would upload to Storage and pass a path instead.
    audio_base64: str = Field(min_length=1)
    filename: str = "audio.m4a"


class TranscribeResponse(BaseModel):
    text: str
    audio_url: str
