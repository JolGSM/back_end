from datetime import date as Date
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.core.security import get_current_user
from app.schemas.calendar_event import EventCreate, EventUpdate, EventResponse
from app.schemas.common import SuccessResponse
from app.services.calendar_service import CalendarService

router = APIRouter(prefix="/calendar/events", tags=["Calendar"])

@router.post("", response_model=SuccessResponse[EventResponse], status_code=201)
def create_event(
    payload: EventCreate,
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = CalendarService(db)
    result = service.create_event(user_id, payload)
    return SuccessResponse(data=result)

@router.get("", response_model=SuccessResponse[list[EventResponse]])
def get_events(
    date: Date | None = None,
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = CalendarService(db)
    result = service.get_events(user_id, date)
    return SuccessResponse(data=result)

@router.get("/{event_id}", response_model=SuccessResponse[EventResponse])
def get_event(
    event_id: int,
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = CalendarService(db)
    result = service.get_event(user_id, event_id)
    return SuccessResponse(data=result)

@router.patch("/{event_id}", response_model=SuccessResponse[EventResponse])
def update_event(
    event_id: int,
    payload: EventUpdate,
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = CalendarService(db)
    result = service.update_event(user_id, event_id, payload)
    return SuccessResponse(data=result)

@router.delete("/{event_id}", response_model=SuccessResponse[dict], status_code=200)
def delete_event(
    event_id: int,
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = CalendarService(db)
    service.delete_event(user_id, event_id)
    return SuccessResponse(data={})
