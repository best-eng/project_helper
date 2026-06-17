"""HTTP routes for thoughts (capture pipeline + CRUD)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from cydyt.core.deps import get_container
from cydyt.features.auth.presentation.dependencies import get_current_user_id

from ..domain.entities import Priority, ThoughtStatus
from ..domain.repositories import ThoughtQuery
from .schemas import (
    ProcessThoughtRequest,
    ThoughtBundleResponse,
    ThoughtResponse,
    ThoughtUpdateRequest,
)

router = APIRouter(prefix="/thoughts", tags=["thoughts"])


@router.post("", response_model=ThoughtBundleResponse, status_code=201)
def process_thought(
    body: ProcessThoughtRequest,
    user_id: str = Depends(get_current_user_id),
    container=Depends(get_container),
):
    bundle = container.process_thought.execute(
        user_id=user_id,
        raw_text=body.raw_text,
        source=body.source,
        audio_url=body.audio_url,
    )
    return ThoughtBundleResponse.from_bundle(bundle)


@router.get("", response_model=list[ThoughtResponse])
def list_thoughts(
    user_id: str = Depends(get_current_user_id),
    container=Depends(get_container),
    archived: bool = Query(default=False),
    favorite: bool | None = Query(default=None),
    category: str | None = Query(default=None),
    priority: Priority | None = Query(default=None),
    status: ThoughtStatus | None = Query(default=None),
    q: str | None = Query(default=None, description="Free-text search"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
):
    query = ThoughtQuery(
        archived=archived,
        favorite=favorite,
        category=category,
        priority=priority,
        status=status,
        search=q,
        limit=limit,
        offset=offset,
    )
    return [ThoughtResponse.from_entity(t) for t in container.list_thoughts.execute(user_id, query)]


@router.get("/{thought_id}", response_model=ThoughtBundleResponse)
def get_thought(
    thought_id: str,
    user_id: str = Depends(get_current_user_id),
    container=Depends(get_container),
):
    return ThoughtBundleResponse.from_bundle(container.get_thought.execute(user_id, thought_id))


@router.patch("/{thought_id}", response_model=ThoughtResponse)
def update_thought(
    thought_id: str,
    body: ThoughtUpdateRequest,
    user_id: str = Depends(get_current_user_id),
    container=Depends(get_container),
):
    changes = {name: getattr(body, name) for name in body.model_fields_set}
    return ThoughtResponse.from_entity(
        container.update_thought.execute(user_id, thought_id, changes)
    )


@router.post("/{thought_id}/reprocess", response_model=ThoughtBundleResponse)
def reprocess_thought(
    thought_id: str,
    user_id: str = Depends(get_current_user_id),
    container=Depends(get_container),
):
    return ThoughtBundleResponse.from_bundle(
        container.reprocess_thought.execute(user_id=user_id, thought_id=thought_id)
    )


@router.delete("/{thought_id}", status_code=204)
def delete_thought(
    thought_id: str,
    user_id: str = Depends(get_current_user_id),
    container=Depends(get_container),
):
    container.delete_thought.execute(user_id, thought_id)
    return None
