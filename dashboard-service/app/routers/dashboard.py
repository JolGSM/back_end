from datetime import date
from fastapi import APIRouter, Depends, Query
from app.core.security import get_current_user, get_raw_token
from app.schemas.dashboard import ExecutionRateResponse, ActivityStatsResponse, PatternResponse
from app.schemas.common import SuccessResponse
from app.services.dashboard_service import dashboard_service
from app.clients import execution_client, session_client, ai_client

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/execution-rate", response_model=SuccessResponse[ExecutionRateResponse])
async def get_execution_rate(
    target_date: date = Query(...),
    user_id: int = Depends(get_current_user),
    token: str = Depends(get_raw_token),
):
    data = await execution_client.get_execution_rate(str(target_date), token)
    result = dashboard_service.build_execution_rate(user_id, data)
    return SuccessResponse(data=result)


@router.get("/activity-stats", response_model=SuccessResponse[ActivityStatsResponse])
async def get_activity_stats(
    user_id: int = Depends(get_current_user),
    token: str = Depends(get_raw_token),
):
    sessions = await session_client.get_sessions(user_id, token)
    result = dashboard_service.calculate_activity_stats(user_id, sessions)
    return SuccessResponse(data=result)


@router.get("/pattern", response_model=SuccessResponse[PatternResponse])
async def get_pattern(
    user_id: int = Depends(get_current_user),
    token: str = Depends(get_raw_token),
):
    cv_data = await ai_client.get_cv_summary(user_id, token)
    result = dashboard_service.extract_pattern(user_id, cv_data)
    return SuccessResponse(data=result)
