from sqlalchemy.orm import Session
from app.repositories.cv_repository import CvRepository
from app.schemas.cv import CvEventCreate, CvEventResponse, CvSummaryResponse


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

    def get_user_summary(self, user_id: int) -> CvSummaryResponse:
        events = self.repo.get_by_user(user_id)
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
