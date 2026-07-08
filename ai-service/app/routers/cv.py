from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.security import get_current_user
from app.db.session import get_db
from app.schemas.common import SuccessResponse
from app.schemas.cv import CvEventCreate, CvEventResponse, CvSummaryResponse
from app.services.cv_service import CvService

router = APIRouter(prefix="/ai/cv", tags=["AI CV"])


@router.post("/sessions/{session_id}/events",
             response_model=SuccessResponse[CvEventResponse], status_code=201)
def record_event(
    session_id: int,
    payload: CvEventCreate,
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db),
):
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
    result = service.get_session_summary(session_id)
    return SuccessResponse(data=result)


@router.get("/users/{user_id}/summary",
            response_model=SuccessResponse[CvSummaryResponse])
def get_user_summary(
    user_id: int,
    _: int = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = CvService(db)
    result = service.get_user_summary(user_id)
    return SuccessResponse(data=result)
