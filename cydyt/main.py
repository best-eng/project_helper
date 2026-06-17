"""FastAPI application factory and ASGI entrypoint.

Run locally with:  uvicorn cydyt.main:app --reload
"""

from __future__ import annotations

from fastapi import FastAPI

from .core.config import get_settings
from .core.di import Container
from .core.errors import install_error_handlers


def create_app(container: Container | None = None) -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="Cydyt API",
        version="0.1.0",
        summary="Personal AI executive assistant — turn raw thought dumps into "
        "structured goals, tasks, ideas and notes.",
    )
    app.state.container = container or Container(settings)
    install_error_handlers(app)

    from .features.auth.presentation.router import router as auth_router
    from .features.capture.presentation.router import router as capture_router
    from .features.profile.presentation.router import router as profile_router
    from .features.thoughts.presentation.analytics_router import router as analytics_router
    from .features.thoughts.presentation.goals_router import router as goals_router
    from .features.thoughts.presentation.ideas_router import router as ideas_router
    from .features.thoughts.presentation.tasks_router import router as tasks_router
    from .features.thoughts.presentation.thoughts_router import router as thoughts_router

    for router in (
        auth_router,
        capture_router,
        thoughts_router,
        tasks_router,
        goals_router,
        ideas_router,
        analytics_router,
        profile_router,
    ):
        app.include_router(router)

    @app.get("/health", tags=["meta"])
    def health():
        container = app.state.container
        return {
            "status": "ok",
            "app": settings.app_name,
            "environment": settings.environment,
            "ai_provider": type(container.ai_provider).__name__,
            "transcription_provider": type(container.transcription_provider).__name__,
        }

    return app


app = create_app()
