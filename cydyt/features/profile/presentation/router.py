"""Profile HTTP routes: settings, data export, account deletion."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from cydyt.core.deps import get_container
from cydyt.features.auth.presentation.dependencies import get_current_user_id
from cydyt.features.auth.presentation.schemas import UserResponse

from .schemas import ProfileUpdateRequest

router = APIRouter(prefix="/profile", tags=["profile"])


@router.get("", response_model=UserResponse)
def get_profile(
    user_id: str = Depends(get_current_user_id),
    container=Depends(get_container),
):
    return UserResponse.from_entity(container.get_current_user.execute(user_id))


@router.patch("", response_model=UserResponse)
def update_profile(
    body: ProfileUpdateRequest,
    user_id: str = Depends(get_current_user_id),
    container=Depends(get_container),
):
    changes = {name: getattr(body, name) for name in body.model_fields_set}
    return UserResponse.from_entity(container.update_profile.execute(user_id, changes))


@router.get("/export")
def export_data(
    user_id: str = Depends(get_current_user_id),
    container=Depends(get_container),
):
    return container.export_user_data.execute(user_id)


@router.delete("")
def delete_account(
    user_id: str = Depends(get_current_user_id),
    container=Depends(get_container),
):
    deleted = container.delete_account.execute(user_id)
    return {"message": "Account deleted", "deleted": deleted}
