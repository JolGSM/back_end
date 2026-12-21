from datetime import datetime
from sqlalchemy.orm import Session
from app.models.cv_event import CvEvent


class CvRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, session_id: int, user_id: int, event_type: str,
                start_time: datetime, end_time: datetime) -> CvEvent:
        duration = int((end_time - start_time).total_seconds())
        event = CvEvent(
            session_id=session_id,
            user_id=user_id,
            event_type=event_type,
            start_time=start_time,
            end_time=end_time,
            duration_seconds=duration,
        )
        self.db.add(event)
        self.db.commit()
        self.db.refresh(event)
        return event

    def get_by_session(self, session_id: int, user_id: int) -> list[CvEvent]:
        return (
            self.db.query(CvEvent)
            .filter(CvEvent.session_id == session_id, CvEvent.user_id == user_id)
            .all()
        )

    def get_by_user(self, user_id: int) -> list[CvEvent]:
        return self.db.query(CvEvent).filter(CvEvent.user_id == user_id).all()
