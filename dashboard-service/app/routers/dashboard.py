import asyncio
from datetime import date, timedelta
from fastapi import APIRouter, Depends, Query
from app.core.security import get_current_user, get_raw_token
from app.schemas.dashboard import ExecutionRateResponse, ActivityStatsResponse, PatternResponse, WeeklyReportResponse
from app.schemas.common import SuccessResponse
from app.services.dashboard_service import dashboard_service, kst_today
from app.clients import execution_client, session_client, ai_client
from app.core.exceptions import DashboardServiceUnavailable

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
    sessions = await session_client.get_sessions(token)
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


@router.get("/weekly-report", response_model=SuccessResponse[WeeklyReportResponse])
async def get_weekly_report(
    start_date: date = Query(default=None),
    user_id: int = Depends(get_current_user),
    token: str = Depends(get_raw_token),
):
    if start_date is None:
        today = kst_today()
        start_date = today - timedelta(days=today.weekday())

    sessions = await session_client.get_sessions(token)

    async def safe_exec_rate(d: date) -> tuple[str, float]:
        try:
            data = await execution_client.get_execution_rate(str(d), token)
            return str(d), float(data.get("execution_rate", 0.0))
        except DashboardServiceUnavailable:
            return str(d), 0.0

    results = await asyncio.gather(*[
        safe_exec_rate(start_date + timedelta(days=i)) for i in range(7)
    ])
    daily_exec = dict(results)

    drowsy_count = 0
    distraction_count = 0
    try:
        # 이번 주 기록만 센다 (공부 시간·세션은 이번 주 기준인데 졸음만 전체 기간이면 비율이 어긋남)
        cv_data = await ai_client.get_cv_summary(
            user_id, token, str(start_date), str(start_date + timedelta(days=6)))
        drowsy_count = cv_data.get("drowsy_count") or 0
        distraction_count = cv_data.get("distraction_count") or 0
    except DashboardServiceUnavailable:
        pass

    result = dashboard_service.calculate_weekly_report(
        user_id, sessions, start_date, daily_exec, drowsy_count, distraction_count
    )
    return SuccessResponse(data=result)
