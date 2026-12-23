from datetime import date as Date
from sqlalchemy.orm import Session
from app.core.exceptions import CalendarEventNotFound, CalendarForbidden, InvalidEventRange
from app.repositories.calendar_repository import CalendarRepository
from app.schemas.calendar_event import EventCreate, EventUpdate, EventResponse, to_utc, to_kst_naive

class CalendarService:
    def __init__(self, db: Session):
        self.repo = CalendarRepository(db)

    def create_event(self, user_id: int, payload: EventCreate) -> EventResponse:
        event = self.repo.create(
            user_id=user_id,
            title=payload.title,
            description=payload.description,
            start_at=to_kst_naive(payload.start_at),
            end_at=to_kst_naive(payload.end_at),
            goal_minutes=payload.goal_minutes,
            priority=payload.priority,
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
        # 한쪽만 수정해도 기존 값과 합쳐서 범위 검증
        new_start, new_end = to_kst_naive(payload.start_at), to_kst_naive(payload.end_at)
        start = new_start or event.start_at
        end = new_end or event.end_at
        if (payload.start_at or payload.end_at) and to_utc(start) >= to_utc(end):
            raise InvalidEventRange()
        changes = payload.model_dump(exclude_none=True)
        if new_start:
            changes["start_at"] = new_start
        if new_end:
            changes["end_at"] = new_end
        updated = self.repo.update(event, **changes)
        return EventResponse.model_validate(updated)

    def delete_event(self, user_id: int, event_id: int) -> None:
        event = self.repo.get_by_id(event_id)
        if not event:
            raise CalendarEventNotFound()
        if event.user_id != user_id:
            raise CalendarForbidden()
        self.repo.delete(event)
