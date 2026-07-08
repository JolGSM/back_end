import json
from datetime import date
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.exceptions import AiNotConfigured, AiServiceUnavailable
from app.repositories.cv_repository import CvRepository
from app.repositories.llm_repository import LlmRepository
from app.schemas.llm import FeedbackResponse, FeedbackListResponse


def _parse_llm_json(text: str) -> dict:
    start = text.find("{")
    end = text.rfind("}") + 1
    return json.loads(text[start:end])


async def _call_claude(prompt: str) -> dict:
    if not settings.anthropic_api_key:
        raise AiNotConfigured()
    try:
        from anthropic import AsyncAnthropic
        client = AsyncAnthropic(api_key=settings.anthropic_api_key)
        message = await client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=512,
            messages=[{"role": "user", "content": prompt}],
        )
        return _parse_llm_json(message.content[0].text)
    except AiNotConfigured:
        raise
    except Exception as e:
        raise AiServiceUnavailable(str(e))


class LlmService:
    def __init__(self, db: Session):
        self.llm_repo = LlmRepository(db)
        self.cv_repo = CvRepository(db)

    async def generate_schedule_feedback(self, user_id: int, target_date: date, events: list[dict]) -> FeedbackResponse:
        if events:
            events_text = "\n".join(
                f"- {e.get('title', '')}: {e.get('start_at', '')[:16]} ~ {e.get('end_at', '')[:16]}"
                for e in events
            )
        else:
            events_text = "오늘 등록된 일정이 없습니다."

        prompt = f"""당신은 학습 계획 분석 AI입니다. 아래 일정을 분석하고 한국어 피드백을 JSON으로 반환하세요.

일정 ({target_date}):
{events_text}

다음 JSON 형식으로만 응답하세요 (다른 텍스트 없이):
{{"summary": "오늘 일정 요약 1-2문장", "suggestions": ["제안1", "제안2"]}}"""

        content = await _call_claude(prompt)
        fb = self.llm_repo.create(user_id, "schedule", content, ref_date=target_date)
        return self._to_response(fb)

    async def get_or_generate_session_feedback(self, user_id: int, session_id: int, session: dict) -> FeedbackResponse:
        existing = self.llm_repo.get_by_session(user_id, session_id)
        if existing:
            return self._to_response(existing)

        total_sec = session.get("total_study_seconds", 0)
        hours, mins = divmod(total_sec // 60, 60)

        cv_events = self.cv_repo.get_by_session(session_id)
        drowsy = [e for e in cv_events if e.event_type == "drowsy"]
        distraction = [e for e in cv_events if e.event_type == "distraction"]

        prompt = f"""당신은 학습 세션 분석 AI입니다. 아래 데이터를 분석하고 한국어 피드백을 JSON으로 반환하세요.

세션 정보:
- 총 학습 시간: {hours}시간 {mins}분
- 졸음 이벤트: {len(drowsy)}회 (총 {sum(e.duration_seconds for e in drowsy)}초)
- 딴짓 이벤트: {len(distraction)}회 (총 {sum(e.duration_seconds for e in distraction)}초)

다음 JSON 형식으로만 응답하세요 (다른 텍스트 없이):
{{"summary": "세션 요약 1문장", "analysis": "집중도 분석 1-2문장", "advice": "다음 세션을 위한 조언 1문장"}}"""

        content = await _call_claude(prompt)
        fb = self.llm_repo.create(user_id, "session", content, ref_session_id=session_id)
        return self._to_response(fb)

    async def generate_daily_feedback(self, user_id: int, target_date: date,
                                       sessions: list[dict], execution: dict, cv_summary: dict) -> FeedbackResponse:
        planned = execution.get("planned_count", 0)
        completed = execution.get("completed_count", 0)
        exec_rate = execution.get("execution_rate", 0.0)

        day_sessions = [
            s for s in sessions
            if s.get("status") == "ended" and s.get("ended_at", "")[:10] == str(target_date)
        ]
        total_sec = sum(s.get("total_study_seconds", 0) for s in day_sessions)
        hours, mins = divmod(total_sec // 60, 60)

        drowsy_count = cv_summary.get("drowsy_count", 0)
        distraction_count = cv_summary.get("distraction_count", 0)

        prompt = f"""당신은 하루 학습 종합 분석 AI입니다. 아래 데이터를 분석하고 한국어 피드백을 JSON으로 반환하세요.

{target_date} 학습 데이터:
- 계획 {planned}개 중 {completed}개 완료 (실행률 {exec_rate}%)
- 완료 세션 {len(day_sessions)}개, 총 학습 {hours}시간 {mins}분
- 졸음 {drowsy_count}회, 딴짓 {distraction_count}회

다음 JSON 형식으로만 응답하세요 (다른 텍스트 없이):
{{"execution_summary": "달성률 요약 1문장", "pattern_analysis": "집중도 패턴 분석 1-2문장", "tomorrow_suggestion": "내일을 위한 제안 1문장"}}"""

        content = await _call_claude(prompt)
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
