"""Domain-level failure types and their HTTP mapping.

The domain raises these technology-agnostic errors; the presentation layer maps
them to HTTP responses via :func:`install_error_handlers`. Nothing here imports
FastAPI at module import time except the handler installer.
"""

from __future__ import annotations


class AppError(Exception):
    """Base class for all expected, mapped application errors."""

    code: str = "app_error"
    status_code: int = 400

    def __init__(
        self,
        message: str,
        *,
        code: str | None = None,
        status_code: int | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        if code is not None:
            self.code = code
        if status_code is not None:
            self.status_code = status_code


class ValidationError(AppError):
    code = "validation_error"
    status_code = 400


class UnauthorizedError(AppError):
    code = "unauthorized"
    status_code = 401


class ForbiddenError(AppError):
    code = "forbidden"
    status_code = 403


class NotFoundError(AppError):
    code = "not_found"
    status_code = 404


class ConflictError(AppError):
    code = "conflict"
    status_code = 409


class QuotaExceededError(AppError):
    code = "quota_exceeded"
    status_code = 429


class AIProcessingError(AppError):
    """Raised by an AIProvider when extraction fails or returns invalid data.

    The processThought pipeline catches this and records the thought as
    ``status="failed"`` instead of writing partial entities.
    """

    code = "ai_processing_error"
    status_code = 502


def install_error_handlers(app) -> None:
    """Register a FastAPI handler that renders AppError as a JSON envelope."""
    from fastapi import Request
    from fastapi.responses import JSONResponse

    @app.exception_handler(AppError)
    async def _handle_app_error(_request: Request, exc: AppError):  # noqa: ANN202
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": {"code": exc.code, "message": exc.message}},
        )
