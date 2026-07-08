from fastapi import APIRouter, Depends
from app.core.security import get_current_user, get_raw_token
from app.schemas.dashboard import BadgeResponse
from app.schemas.common import SuccessResponse
from app.services.dashboard_service import dashboard_service
from app.clients import session_client

router = APIRouter(tags=["Badges"])


@router.get("/badges", response_model=SuccessResponse[list[BadgeResponse]])
async def get_badges(
    user_id: int = Depends(get_current_user),
    token: str = Depends(get_raw_token),
):
    sessions = await session_client.get_sessions(token)
    result = dashboard_service.calculate_badges(user_id, sessions)
    return SuccessResponse(data=result)
