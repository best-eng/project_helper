"""HTTP routes for tasks (cross-thought queries + edit/delete)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from cydyt.core.deps import get_container
from cydyt.features.auth.presentation.dependencies import get_current_user_id

from ..domain.entities import Priority, TaskStatus
from .schemas import TaskResponse, TaskUpdateRequest

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.get("", response_model=list[TaskResponse])
def list_tasks(
    user_id: str = Depends(get_current_user_id),
    container=Depends(get_container),
    status: TaskStatus | None = Query(default=None),
    priority: Priority | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
):
    tasks = container.list_tasks.execute(
        user_id, status=status, priority=priority, limit=limit, offset=offset
    )
    return [TaskResponse.from_entity(t) for t in tasks]


@router.patch("/{task_id}", response_model=TaskResponse)
def update_task(
    task_id: str,
    body: TaskUpdateRequest,
    user_id: str = Depends(get_current_user_id),
    container=Depends(get_container),
):
    changes = {name: getattr(body, name) for name in body.model_fields_set}
    return TaskResponse.from_entity(container.update_task.execute(user_id, task_id, changes))


@router.delete("/{task_id}", status_code=204)
def delete_task(
    task_id: str,
    user_id: str = Depends(get_current_user_id),
    container=Depends(get_container),
):
    container.delete_task.execute(user_id, task_id)
    return None
