from fastapi import APIRouter, Depends
from app.core.security import get_current_user
from app.schemas.dashboard import ExecutionRateResponse, ActivityStatsResponse
from app.schemas.common import SuccessResponse

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])

@router.get("/execution-rate", response_model=SuccessResponse[ExecutionRateResponse])
async def get_execution_rate(user_id: int = Depends(get_current_user)):
    from datetime import date
    result = ExecutionRateResponse(user_id=user_id, date=date.today(), execution_rate=0.0)
    return SuccessResponse(data=result)

@router.get("/activity-stats", response_model=SuccessResponse[ActivityStatsResponse])
async def get_activity_stats(user_id: int = Depends(get_current_user)):
    result = ActivityStatsResponse(
        user_id=user_id,
        total_study_seconds=0,
        session_count=0,
        average_study_seconds=0.0
    )
    return SuccessResponse(data=result)

@router.get("/pattern", response_model=SuccessResponse[dict])
async def get_pattern(user_id: int = Depends(get_current_user)):
    return SuccessResponse(data={"user_id": user_id, "pattern_summary": ""})
