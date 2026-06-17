"""Capture: audio transcription endpoint (Whisper seam)."""

from __future__ import annotations

import base64

from tests.helpers import FakeTranscriptionProvider, register_user


def _audio_payload(data: bytes = b"fake-audio-bytes") -> dict:
    return {"audio_base64": base64.b64encode(data).decode("ascii"), "filename": "note.m4a"}


def test_transcribe_unavailable_without_provider(client):
    # Default test container uses the stub provider.
    headers, _ = register_user(client)
    response = client.post("/capture/transcribe", json=_audio_payload(), headers=headers)
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "transcription_unavailable"


def test_transcribe_with_provider_returns_text_and_stores_audio(make_app):
    fake = FakeTranscriptionProvider(text="позвонить клиенту")
    client, _ = make_app(transcription_provider=fake)
    headers, _ = register_user(client)

    response = client.post("/capture/transcribe", json=_audio_payload(b"hello"), headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert body["text"] == "позвонить клиенту"
    assert body["audio_url"].endswith("note.m4a")
    assert fake.calls and fake.calls[0][0] == b"hello"

    # The transcript can drive the pipeline, with the audio_url carried through.
    created = client.post(
        "/thoughts",
        json={"raw_text": body["text"], "source": "voice", "audio_url": body["audio_url"]},
        headers=headers,
    ).json()
    assert created["thought"]["source"] == "voice"
    assert created["thought"]["audio_url"] == body["audio_url"]


def test_transcribe_rejects_invalid_base64(client):
    headers, _ = register_user(client)
    response = client.post(
        "/capture/transcribe",
        json={"audio_base64": "not valid!!", "filename": "x"},
        headers=headers,
    )
    assert response.status_code == 400
