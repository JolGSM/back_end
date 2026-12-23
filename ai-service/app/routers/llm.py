from collections import defaultdict, deque
from time import monotonic

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.core.security import get_current_user, get_raw_token
from app.db.session import get_db
from app.schemas.common import SuccessResponse
from app.schemas.llm import (
    ScheduleFeedbackRequest, DailyFeedbackRequest,
    FeedbackResponse, FeedbackListResponse, ChatRequest, ChatResponse,
)
from app.services.llm_service import LlmService
from app.clients import calendar_client, session_client, execution_client, chatbot_client
from app.core.exceptions import ChatbotRateLimited, FeedbackRateLimited

router = APIRouter(prefix="/ai/llm", tags=["AI LLM"])

CHAT_LIMIT = 10  # 사용자당 1분 질문 수 (LLM 키 한도 보호)
# shortcut: 프로세스 메모리 카운터 — 워커·인스턴스를 늘리면 Redis 같은 공유 저장소로 옮긴다
chat_calls: defaultdict[int, deque] = defaultdict(deque)
FEEDBACK_LIMIT = 10  # 사용자당 1분 피드백 생성 요청 수 (LLM 한도 보호)
feedback_calls: defaultdict[int, deque] = defaultdict(deque)


def limit_chat(user_id: int = Depends(get_current_user)) -> None:
    calls, now = chat_calls[user_id], monotonic()
    while calls and now - calls[0] >= 60:
        calls.popleft()
    if len(calls) >= CHAT_LIMIT:
        raise ChatbotRateLimited()
    calls.append(now)


def limit_feedback(user_id: int = Depends(get_current_user)) -> None:
    calls, now = feedback_calls[user_id], monotonic()
    while calls and now - calls[0] >= 60:
        calls.popleft()
    if len(calls) >= FEEDBACK_LIMIT:
        raise FeedbackRateLimited()
    calls.append(now)


@router.post("/chat", response_model=SuccessResponse[ChatResponse], dependencies=[Depends(limit_chat)])
async def chat(payload: ChatRequest):
    history = [turn.model_dump() for turn in payload.history]
    answer = await chatbot_client.request_chat(payload.message, history)
    return SuccessResponse(data=ChatResponse(answer=answer))


@router.post("/feedback/schedule", response_model=SuccessResponse[FeedbackResponse], dependencies=[Depends(limit_feedback)])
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


@router.get("/feedback/session/{session_id}", response_model=SuccessResponse[FeedbackResponse], dependencies=[Depends(limit_feedback)])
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


@router.post("/feedback/daily", response_model=SuccessResponse[FeedbackResponse], dependencies=[Depends(limit_feedback)])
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
