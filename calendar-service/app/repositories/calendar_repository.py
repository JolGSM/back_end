from sqlalchemy.orm import Session
from app.models.calendar_event import CalendarEvent

class CalendarRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, event_id: int) -> CalendarEvent | None:
        return self.db.query(CalendarEvent).filter(CalendarEvent.event_id == event_id).first()

    def get_by_user(self, user_id: int) -> list[CalendarEvent]:
        return self.db.query(CalendarEvent).filter(CalendarEvent.user_id == user_id).all()

    def create(self, user_id: int, title: str, description: str | None, start_at, end_at) -> CalendarEvent:
        event = CalendarEvent(
            user_id=user_id, title=title, description=description,
            start_at=start_at, end_at=end_at
        )
        self.db.add(event)
        self.db.commit()
        self.db.refresh(event)
        return event

    def update(self, event: CalendarEvent, **kwargs) -> CalendarEvent:
        for key, value in kwargs.items():
            if value is not None:
                setattr(event, key, value)
        self.db.commit()
        self.db.refresh(event)
        return event

    def delete(self, event: CalendarEvent) -> None:
        self.db.delete(event)
        self.db.commit()
