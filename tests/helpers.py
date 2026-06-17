"""Shared test helpers and controllable test doubles."""

from __future__ import annotations

from cydyt.core.errors import AIProcessingError
from cydyt.features.capture.domain.transcription_provider import TranscriptionProvider
from cydyt.features.thoughts.data.ai_rule_based import RuleBasedAIProvider
from cydyt.features.thoughts.domain.ai_provider import AIProvider
from cydyt.features.thoughts.domain.entities import AIExtraction, ThoughtSource


# ----------------------------------------------------------------- auth helpers
def register(
    client,
    email: str = "user@example.com",
    password: str = "supersecret",
    display_name: str = "User",
):
    response = client.post(
        "/auth/signup",
        json={"email": email, "password": password, "display_name": display_name},
    )
    assert response.status_code == 201, response.text
    body = response.json()
    return body["access_token"], body["user"]["id"]


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def register_user(client, **kwargs) -> tuple[dict[str, str], str]:
    token, user_id = register(client, **kwargs)
    return auth_headers(token), user_id


# ----------------------------------------------------------------- test doubles
class AlwaysFailingAIProvider(AIProvider):
    def extract(self, raw_text: str, source: ThoughtSource) -> AIExtraction:
        raise AIProcessingError("simulated AI failure")


class ToggleAIProvider(AIProvider):
    """Fails until ``fail`` is set False, then delegates to a real provider."""

    def __init__(self) -> None:
        self.fail = True
        self._delegate = RuleBasedAIProvider()

    def extract(self, raw_text: str, source: ThoughtSource) -> AIExtraction:
        if self.fail:
            raise AIProcessingError("simulated AI failure")
        return self._delegate.extract(raw_text, source)


class SucceedThenFailAIProvider(AIProvider):
    """Succeeds on the first call, fails on every subsequent call.

    Used to exercise reprocess-after-success-that-fails.
    """

    def __init__(self) -> None:
        self.calls = 0
        self._delegate = RuleBasedAIProvider()

    def extract(self, raw_text: str, source: ThoughtSource) -> AIExtraction:
        self.calls += 1
        if self.calls == 1:
            return self._delegate.extract(raw_text, source)
        raise AIProcessingError("simulated AI failure")


class FakeTranscriptionProvider(TranscriptionProvider):
    def __init__(self, text: str = "разобрать входящие письма") -> None:
        self.text = text
        self.calls: list[tuple[bytes, str]] = []

    def transcribe(self, audio: bytes, filename: str) -> str:
        self.calls.append((audio, filename))
        return self.text
