"""HTTP routes for goals."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from cydyt.core.deps import get_container
from cydyt.features.auth.presentation.dependencies import get_current_user_id

from ..domain.entities import GoalStatus
from .schemas import GoalResponse, GoalUpdateRequest

router = APIRouter(prefix="/goals", tags=["goals"])


@router.get("", response_model=list[GoalResponse])
def list_goals(
    user_id: str = Depends(get_current_user_id),
    container=Depends(get_container),
    status: GoalStatus | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
):
    goals = container.list_goals.execute(user_id, status=status, limit=limit, offset=offset)
    return [GoalResponse.from_entity(g) for g in goals]


@router.patch("/{goal_id}", response_model=GoalResponse)
def update_goal(
    goal_id: str,
    body: GoalUpdateRequest,
    user_id: str = Depends(get_current_user_id),
    container=Depends(get_container),
):
    changes = {name: getattr(body, name) for name in body.model_fields_set}
    return GoalResponse.from_entity(container.update_goal.execute(user_id, goal_id, changes))


@router.delete("/{goal_id}", status_code=204)
def delete_goal(
    goal_id: str,
    user_id: str = Depends(get_current_user_id),
    container=Depends(get_container),
):
    container.delete_goal.execute(user_id, goal_id)
    return None
