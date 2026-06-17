"""HTTP route for analytics (counters + weekly activity)."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from cydyt.core.deps import get_container
from cydyt.features.auth.presentation.dependencies import get_current_user_id

from .schemas import AnalyticsResponse

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("", response_model=AnalyticsResponse)
def get_analytics(
    user_id: str = Depends(get_current_user_id),
    container=Depends(get_container),
):
    return AnalyticsResponse.from_entity(container.get_analytics.execute(user_id))
