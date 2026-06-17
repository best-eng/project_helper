"""Application configuration loaded from environment variables.

Kept in the core layer and consumed only by the composition root (`core.di`).
Domain and use-case code never reads configuration directly.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="CYDYT_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Cydyt"
    environment: str = "development"

    # --- Auth ---
    jwt_secret: str = "dev-insecure-secret-change-me"
    jwt_expires_minutes: int = 60 * 24 * 7  # 7 days
    pbkdf2_iterations: int = 200_000
    min_password_length: int = 8

    # --- AI ---
    ai_provider: str = "auto"  # auto | openai | rule_based
    openai_api_key: str | None = None
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-4o-mini"
    openai_timeout_seconds: float = 30.0

    # --- Transcription (Whisper) ---
    transcription_provider: str = "auto"  # auto | openai | stub
    whisper_model: str = "whisper-1"

    # --- Quota guard ---
    daily_quota: int = 50

    @property
    def is_production(self) -> bool:
        return self.environment.lower() in {"production", "prod"}


@lru_cache
def get_settings() -> Settings:
    return Settings()
