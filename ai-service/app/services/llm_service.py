import json
from datetime import date
from sqlalchemy.orm import Session
from app.repositories.cv_repository import CvRepository
from app.repositories.llm_repository import LlmRepository
from app.schemas.llm import FeedbackResponse, FeedbackListResponse
from app.clients import ai_client


class LlmService:
    def __init__(self, db: Session):
        self.llm_repo = LlmRepository(db)
        self.cv_repo = CvRepository(db)

    async def generate_schedule_feedback(
        self, user_id: int, target_date: date, events: list[dict], token: str
    ) -> FeedbackResponse:
        content = await ai_client.request_generate("schedule", {"calendar_events": events[:100]}, token)
        fb = self.llm_repo.create(user_id, "schedule", content, ref_date=target_date)
        return self._to_response(fb)

    async def get_or_generate_session_feedback(
        self, user_id: int, session_id: int, session: dict, token: str
    ) -> FeedbackResponse:
        existing = self.llm_repo.get_by_session(user_id, session_id)
        if existing:
            return self._to_response(existing)

        cv_events = self.cv_repo.get_by_session(session_id, user_id)
        drowsy = [e for e in cv_events if e.event_type == "drowsy"]
        distraction = [e for e in cv_events if e.event_type == "distraction"]
        cv_summary = {
            "drowsy_count": len(drowsy),
            "total_drowsy_seconds": sum(e.duration_seconds for e in drowsy),
            "distraction_count": len(distraction),
            "total_distraction_seconds": sum(e.duration_seconds for e in distraction),
        }
        content = await ai_client.request_generate("session", {"session": session, "cv_summary": cv_summary}, token)
        fb = self.llm_repo.create(user_id, "session", content, ref_session_id=session_id)
        return self._to_response(fb)

    async def generate_daily_feedback(
        self, user_id: int, target_date: date, sessions: list[dict], execution: dict, token: str
    ) -> FeedbackResponse:
        content = await ai_client.request_generate("daily", {"sessions": sessions[-100:], "execution": execution}, token)
        fb = self.llm_repo.create(user_id, "daily", content, ref_date=target_date)
        return self._to_response(fb)

    def get_history(self, user_id: int, feedback_type: str | None, page: int, size: int) -> FeedbackListResponse:
        items, total = self.llm_repo.get_by_user_paginated(user_id, feedback_type, page, size)
        feedbacks = [
            {
                "feedback_id": fb.feedback_id,
                "feedback_type": fb.feedback_type,
                "status": fb.status,
                "content": json.loads(fb.content),
                "created_at": fb.created_at.isoformat(),
            }
            for fb in items
        ]
        return FeedbackListResponse(feedbacks=feedbacks, page=page, size=size, total=total)

    def _to_response(self, fb) -> FeedbackResponse:
        return FeedbackResponse(
            feedback_id=fb.feedback_id,
            status=fb.status,
            content=json.loads(fb.content),
        )
