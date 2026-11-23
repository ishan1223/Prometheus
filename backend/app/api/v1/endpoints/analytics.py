from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import CurrentUser, get_analytics_service
from app.schemas.analytics import AnalyticsOverview
from app.services.analytics_service import AnalyticsService

router = APIRouter()


@router.get("/overview", response_model=AnalyticsOverview)
def get_overview(
    current_user: CurrentUser,
    analytics_service: Annotated[AnalyticsService, Depends(get_analytics_service)],
) -> AnalyticsOverview:
    return analytics_service.overview(current_user.id)
