import json
from datetime import date, datetime, timedelta, timezone
from sqlalchemy.orm import Session
from app.repositories.cv_repository import CvRepository
from app.repositories.llm_repository import LlmRepository
from app.schemas.llm import FeedbackResponse, FeedbackListResponse
from app.clients import ai_client
from app.core.exceptions import FeedbackSessionNotEnded

KST = timezone(timedelta(hours=9))
_TIME_KEYS = ("started_at", "ended_at", "paused_at", "created_at")


def _parse(value) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt  # 타임존 없는 값은 UTC


def to_kst(session: dict) -> dict:
    """세션의 시각 값을 한국 시간(+09:00)으로 바꿔 LLM 에 넘긴다. UTC 그대로 주면 17시를 아침 8시로 읽는다."""
    out = dict(session)
    for key in _TIME_KEYS:
        dt = _parse(out.get(key))
        if dt is not None:
            out[key] = dt.astimezone(KST).isoformat()
    return out


def session_kst_date(session: dict) -> date | None:
    dt = _parse(session.get("ended_at")) or _parse(session.get("started_at"))
    return dt.astimezone(KST).date() if dt else None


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

        if session.get("status") != "ended":  # 진행 중·일시정지 세션은 요약이 달라지므로 만들지 않는다
            raise FeedbackSessionNotEnded()

        cv_events = self.cv_repo.get_by_session(session_id, user_id)
        drowsy = [e for e in cv_events if e.event_type == "drowsy"]
        distraction = [e for e in cv_events if e.event_type == "distraction"]
        cv_summary = {
            "drowsy_count": len(drowsy),
            "total_drowsy_seconds": sum(e.duration_seconds for e in drowsy),
            "distraction_count": len(distraction),
            "total_distraction_seconds": sum(e.duration_seconds for e in distraction),
        }
        content = await ai_client.request_generate("session", {"session": to_kst(session), "cv_summary": cv_summary}, token)
        fb = self.llm_repo.create(user_id, "session", content, ref_session_id=session_id)
        return self._to_response(fb)

    async def generate_daily_feedback(
        self, user_id: int, target_date: date, sessions: list[dict], execution: dict, token: str
    ) -> FeedbackResponse:
        # 그날(KST) 끝난 세션만 넘긴다. 전체를 넘기면 다른 날 기록이 하루 피드백에 섞인다
        day_sessions = [to_kst(s) for s in sessions if session_kst_date(s) == target_date]
        content = await ai_client.request_generate("daily", {"sessions": day_sessions[-100:], "execution": execution}, token)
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
