from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.core.security import get_current_user, get_raw_token
from app.db.session import get_db
from app.schemas.common import SuccessResponse
from app.schemas.llm import (
    ScheduleFeedbackRequest, DailyFeedbackRequest,
    FeedbackResponse, FeedbackListResponse,
)
from app.services.llm_service import LlmService
from app.clients import calendar_client, session_client, execution_client

router = APIRouter(prefix="/ai/llm", tags=["AI LLM"])


@router.post("/feedback/schedule", response_model=SuccessResponse[FeedbackResponse])
async def schedule_feedback(
    payload: ScheduleFeedbackRequest,
    user_id: int = Depends(get_current_user),
    token: str = Depends(get_raw_token),
    db: Session = Depends(get_db),
):
    events = await calendar_client.get_events_by_date(str(payload.date), token)
    service = LlmService(db)
    result = await service.generate_schedule_feedback(user_id, payload.date, events, token)
    return SuccessResponse(data=result)


@router.get("/feedback/session/{session_id}", response_model=SuccessResponse[FeedbackResponse])
async def session_feedback(
    session_id: int,
    user_id: int = Depends(get_current_user),
    token: str = Depends(get_raw_token),
    db: Session = Depends(get_db),
):
    session = await session_client.get_session(session_id, token)
    service = LlmService(db)
    result = await service.get_or_generate_session_feedback(user_id, session_id, session, token)
    return SuccessResponse(data=result)


@router.post("/feedback/daily", response_model=SuccessResponse[FeedbackResponse])
async def daily_feedback(
    payload: DailyFeedbackRequest,
    user_id: int = Depends(get_current_user),
    token: str = Depends(get_raw_token),
    db: Session = Depends(get_db),
):
    sessions = await session_client.get_sessions(token)
    execution = await execution_client.get_execution_rate(str(payload.date), token)
    service = LlmService(db)
    result = await service.generate_daily_feedback(user_id, payload.date, sessions, execution, token)
    return SuccessResponse(data=result)


@router.get("/feedback", response_model=SuccessResponse[FeedbackListResponse])
def get_feedback_history(
    type: str | None = Query(default=None, pattern="^(schedule|session|daily)$"),
    page: int = Query(default=1, ge=1),
    size: int = Query(default=10, ge=1, le=100),
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = LlmService(db)
    result = service.get_history(user_id, type, page, size)
    return SuccessResponse(data=result)
