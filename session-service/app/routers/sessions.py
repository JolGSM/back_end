from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session as DBSession
from app.db.session import get_db
from app.core.security import get_current_user
from app.schemas.session import SessionSummaryResponse
from app.schemas.common import SuccessResponse
from app.services.session_service import SessionService

router = APIRouter(prefix="/sessions", tags=["Sessions"])

@router.post("", response_model=SuccessResponse[SessionSummaryResponse], status_code=201)
def start_session(
    user_id: int = Depends(get_current_user),
    db: DBSession = Depends(get_db)
):
    service = SessionService(db)
    result = service.start_session(user_id)
    return SuccessResponse(data=result)

@router.post("/{session_id}/pause", response_model=SuccessResponse[SessionSummaryResponse])
def pause_session(
    session_id: int,
    user_id: int = Depends(get_current_user),
    db: DBSession = Depends(get_db)
):
    service = SessionService(db)
    result = service.pause_session(user_id, session_id)
    return SuccessResponse(data=result)

@router.post("/{session_id}/resume", response_model=SuccessResponse[SessionSummaryResponse])
def resume_session(
    session_id: int,
    user_id: int = Depends(get_current_user),
    db: DBSession = Depends(get_db)
):
    service = SessionService(db)
    result = service.resume_session(user_id, session_id)
    return SuccessResponse(data=result)

@router.post("/{session_id}/end", response_model=SuccessResponse[SessionSummaryResponse])
def end_session(
    session_id: int,
    user_id: int = Depends(get_current_user),
    db: DBSession = Depends(get_db)
):
    service = SessionService(db)
    result = service.end_session(user_id, session_id)
    return SuccessResponse(data=result)

@router.get("/{session_id}", response_model=SuccessResponse[SessionSummaryResponse])
def get_session(
    session_id: int,
    user_id: int = Depends(get_current_user),
    db: DBSession = Depends(get_db)
):
    service = SessionService(db)
    result = service.get_session(user_id, session_id)
    return SuccessResponse(data=result)

@router.get("", response_model=SuccessResponse[list[SessionSummaryResponse]])
def get_sessions(
    user_id: int = Depends(get_current_user),
    db: DBSession = Depends(get_db)
):
    service = SessionService(db)
    result = service.get_sessions(user_id)
    return SuccessResponse(data=result)
