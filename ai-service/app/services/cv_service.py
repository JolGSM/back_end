from datetime import date, datetime, timedelta, timezone

from sqlalchemy.orm import Session
from app.repositories.cv_repository import CvRepository
from app.schemas.cv import CvEventCreate, CvEventResponse, CvSummaryResponse


KST = timezone(timedelta(hours=9))


def _in_period(event, start: date | None, end: date | None) -> bool:
    """이벤트 시작 시각(KST 날짜)이 start~end(포함)에 드는지. 둘 다 None이면 전체 기간."""
    t = event.start_time
    if t.tzinfo is None:  # DB에서 offset 없이 읽히면 UTC로 간주
        t = t.replace(tzinfo=timezone.utc)
    day = t.astimezone(KST).date()
    return (start is None or day >= start) and (end is None or day <= end)


class CvService:
    def __init__(self, db: Session):
        self.repo = CvRepository(db)

    def record_event(self, session_id: int, user_id: int, payload: CvEventCreate) -> CvEventResponse:
        event = self.repo.create(
            session_id=session_id,
            user_id=user_id,
            event_type=payload.event_type,
            start_time=payload.start_time,
            end_time=payload.end_time,
        )
        return CvEventResponse.model_validate(event)

    def get_session_summary(self, session_id: int, user_id: int) -> CvSummaryResponse:
        events = self.repo.get_by_session(session_id, user_id)
        return self._aggregate(events)

    def get_user_summary(self, user_id: int, start_date: date | None = None,
                         end_date: date | None = None) -> CvSummaryResponse:
        events = [e for e in self.repo.get_by_user(user_id) if _in_period(e, start_date, end_date)]
        return self._aggregate(events)

    def _aggregate(self, events) -> CvSummaryResponse:
        drowsy = [e for e in events if e.event_type == "drowsy"]
        distraction = [e for e in events if e.event_type == "distraction"]
        return CvSummaryResponse(
            drowsy_count=len(drowsy),
            total_drowsy_seconds=sum(e.duration_seconds for e in drowsy),
            distraction_count=len(distraction),
            total_distraction_seconds=sum(e.duration_seconds for e in distraction),
        )
