from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.clients import session_client
from app.core.exceptions import CvForbidden
from app.core.security import get_current_user, get_raw_token
from app.db.session import get_db
from app.schemas.common import SuccessResponse
from app.schemas.cv import CvEventCreate, CvEventResponse, CvSummaryResponse
from app.services.cv_service import CvService

router = APIRouter(prefix="/ai/cv", tags=["AI CV"])


@router.post("/sessions/{session_id}/events",
             response_model=SuccessResponse[CvEventResponse], status_code=201)
async def record_event(
    session_id: int,
    payload: CvEventCreate,
    user_id: int = Depends(get_current_user),
    token: str = Depends(get_raw_token),
    db: Session = Depends(get_db),
):
    # 본인 세션인지 session-service 가 사용자 토큰으로 검증 (타인 세션이면 실패)
    await session_client.get_session(session_id, token)
    service = CvService(db)
    result = service.record_event(session_id, user_id, payload)
    return SuccessResponse(data=result)


@router.get("/sessions/{session_id}/summary",
            response_model=SuccessResponse[CvSummaryResponse])
def get_session_summary(
    session_id: int,
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = CvService(db)
    result = service.get_session_summary(session_id, user_id)
    return SuccessResponse(data=result)


@router.get("/users/{user_id}/summary",
            response_model=SuccessResponse[CvSummaryResponse])
def get_user_summary(
    user_id: int,
    start_date: date | None = Query(default=None, description="이 날(KST)부터. 없으면 전체 기간"),
    end_date: date | None = Query(default=None, description="이 날(KST)까지(포함)"),
    caller_id: int = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if caller_id != user_id:
        raise CvForbidden()
    service = CvService(db)
    result = service.get_user_summary(user_id, start_date, end_date)
    return SuccessResponse(data=result)
