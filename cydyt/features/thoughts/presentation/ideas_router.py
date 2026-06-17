"""HTTP routes for ideas."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from cydyt.core.deps import get_container
from cydyt.features.auth.presentation.dependencies import get_current_user_id

from .schemas import IdeaResponse, IdeaUpdateRequest

router = APIRouter(prefix="/ideas", tags=["ideas"])


@router.get("", response_model=list[IdeaResponse])
def list_ideas(
    user_id: str = Depends(get_current_user_id),
    container=Depends(get_container),
    category: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
):
    ideas = container.list_ideas.execute(user_id, category=category, limit=limit, offset=offset)
    return [IdeaResponse.from_entity(i) for i in ideas]


@router.patch("/{idea_id}", response_model=IdeaResponse)
def update_idea(
    idea_id: str,
    body: IdeaUpdateRequest,
    user_id: str = Depends(get_current_user_id),
    container=Depends(get_container),
):
    changes = {name: getattr(body, name) for name in body.model_fields_set}
    return IdeaResponse.from_entity(container.update_idea.execute(user_id, idea_id, changes))


@router.delete("/{idea_id}", status_code=204)
def delete_idea(
    idea_id: str,
    user_id: str = Depends(get_current_user_id),
    container=Depends(get_container),
):
    container.delete_idea.execute(user_id, idea_id)
    return None
