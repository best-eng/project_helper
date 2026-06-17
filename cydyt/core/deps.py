"""Presentation helpers for reaching the composition root from requests.

Kept dependency-free (no import of the Container type) so routers can import it
without creating import cycles with `core.di`.
"""

from __future__ import annotations

from fastapi import Request


def get_container(request: Request):
    """Return the application Container stored on app state at startup."""
    return request.app.state.container
