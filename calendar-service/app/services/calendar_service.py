from datetime import date as Date
from sqlalchemy.orm import Session
from app.core.exceptions import CalendarEventNotFound, CalendarForbidden
from app.repositories.calendar_repository import CalendarRepository
from app.schemas.calendar_event import EventCreate, EventUpdate, EventResponse

class CalendarService:
    def __init__(self, db: Session):
        self.repo = CalendarRepository(db)

    def create_event(self, user_id: int, payload: EventCreate) -> EventResponse:
        event = self.repo.create(
            user_id=user_id,
            title=payload.title,
            description=payload.description,
            start_at=payload.start_at,
            end_at=payload.end_at,
        )
        return EventResponse.model_validate(event)

    def get_events(self, user_id: int, target_date: Date | None = None) -> list[EventResponse]:
        if target_date:
            events = self.repo.get_by_user_and_date(user_id, target_date)
        else:
            events = self.repo.get_by_user(user_id)
        return [EventResponse.model_validate(e) for e in events]

    def get_event(self, user_id: int, event_id: int) -> EventResponse:
        event = self.repo.get_by_id(event_id)
        if not event:
            raise CalendarEventNotFound()
        if event.user_id != user_id:
            raise CalendarForbidden()
        return EventResponse.model_validate(event)

    def update_event(self, user_id: int, event_id: int, payload: EventUpdate) -> EventResponse:
        event = self.repo.get_by_id(event_id)
        if not event:
            raise CalendarEventNotFound()
        if event.user_id != user_id:
            raise CalendarForbidden()
        updated = self.repo.update(event, **payload.model_dump(exclude_none=True))
        return EventResponse.model_validate(updated)

    def delete_event(self, user_id: int, event_id: int) -> None:
        event = self.repo.get_by_id(event_id)
        if not event:
            raise CalendarEventNotFound()
        if event.user_id != user_id:
            raise CalendarForbidden()
        self.repo.delete(event)
