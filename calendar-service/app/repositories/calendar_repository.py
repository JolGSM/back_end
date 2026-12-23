from datetime import date as Date
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.models.calendar_event import CalendarEvent

class CalendarRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, event_id: int) -> CalendarEvent | None:
        return self.db.query(CalendarEvent).filter(CalendarEvent.event_id == event_id).first()

    def get_by_user(self, user_id: int) -> list[CalendarEvent]:
        return self.db.query(CalendarEvent).filter(CalendarEvent.user_id == user_id).all()

    def get_by_user_and_date(self, user_id: int, target_date: Date) -> list[CalendarEvent]:
        # start_at의 날짜 부분만 추출해서 target_date와 비교
        return (
            self.db.query(CalendarEvent)
            .filter(
                CalendarEvent.user_id == user_id,
                func.date(CalendarEvent.start_at) == target_date,
            )
            .all()
        )

    def create(self, user_id: int, title: str, description: str | None, start_at, end_at,
               goal_minutes: int | None = None, priority: str = "보통") -> CalendarEvent:
        event = CalendarEvent(
            user_id=user_id, title=title, description=description,
            start_at=start_at, end_at=end_at, goal_minutes=goal_minutes, priority=priority, completed=False,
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
