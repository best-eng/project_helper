"""Pytest fixtures: a deterministic Container + TestClient builder."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from cydyt.core.clock import FixedClock
from cydyt.core.config import Settings
from cydyt.core.di import Container
from cydyt.main import create_app


@pytest.fixture
def clock() -> FixedClock:
    return FixedClock(datetime(2026, 6, 17, 12, 0, 0, tzinfo=UTC))


def _settings(**overrides) -> Settings:
    base = dict(
        jwt_secret="test-secret",
        environment="test",
        ai_provider="rule_based",
        transcription_provider="stub",
        daily_quota=50,
    )
    base.update(overrides)
    return Settings(**base)


@pytest.fixture
def make_app(clock):
    """Factory: build (client, container) with optional overrides.

    Reuses the single `clock` fixture instance so tests can advance time and have
    quota windows / analytics buckets react.
    """

    def _make(*, settings_overrides=None, ai_provider=None, transcription_provider=None):
        settings = _settings(**(settings_overrides or {}))
        container = Container(
            settings,
            clock,
            ai_provider=ai_provider,
            transcription_provider=transcription_provider,
        )
        app = create_app(container)
        return TestClient(app), container

    return _make


@pytest.fixture
def client(make_app) -> TestClient:
    test_client, _container = make_app()
    return test_client
