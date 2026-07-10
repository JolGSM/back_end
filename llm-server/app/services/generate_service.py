import json
from app.core.config import settings
from app.core.exceptions import AiNotConfigured, AiServiceUnavailable, ValidationError


def _parse_json(text: str) -> dict:
    start = text.find("{")
    end = text.rfind("}") + 1
    return json.loads(text[start:end])


def _build_prompt(feedback_type: str, context: dict) -> str:
    if feedback_type == "schedule":
        events = context.get("calendar_events", [])
        if events:
            events_text = "\n".join(
                f"- {e.get('title', '')}: {e.get('start_at', '')[:16]} ~ {e.get('end_at', '')[:16]}"
                for e in events
            )
        else:
            events_text = "오늘 등록된 일정이 없습니다."
        return (
            f"당신은 학습 계획 분석 AI입니다. 아래 일정을 분석하고 한국어 피드백을 JSON으로 반환하세요.\n\n"
            f"일정:\n{events_text}\n\n"
            f'다음 JSON 형식으로만 응답하세요 (다른 텍스트 없이):\n'
            f'{{"summary": "오늘 일정 요약 1-2문장", "suggestions": ["제안1", "제안2"]}}'
        )

    if feedback_type == "session":
        session = context.get("session", {})
        cv = context.get("cv_summary", {})
        total_sec = session.get("total_study_seconds", 0)
        hours, mins = divmod(total_sec // 60, 60)
        return (
            f"당신은 학습 세션 분석 AI입니다. 아래 데이터를 분석하고 한국어 피드백을 JSON으로 반환하세요.\n\n"
            f"세션 정보:\n"
            f"- 총 학습 시간: {hours}시간 {mins}분\n"
            f"- 졸음 이벤트: {cv.get('drowsy_count', 0)}회 (총 {cv.get('total_drowsy_seconds', 0)}초)\n"
            f"- 딴짓 이벤트: {cv.get('distraction_count', 0)}회 (총 {cv.get('total_distraction_seconds', 0)}초)\n\n"
            f'다음 JSON 형식으로만 응답하세요 (다른 텍스트 없이):\n'
            f'{{"summary": "세션 요약 1문장", "analysis": "집중도 분석 1-2문장", "advice": "다음 세션을 위한 조언 1문장"}}'
        )

    if feedback_type == "daily":
        sessions = context.get("sessions", [])
        execution = context.get("execution", {})
        planned = execution.get("planned_count", 0)
        completed = execution.get("completed_count", 0)
        exec_rate = execution.get("execution_rate", 0.0)
        ended = [s for s in sessions if s.get("status") == "ended"]
        total_sec = sum(s.get("total_study_seconds", 0) for s in ended)
        hours, mins = divmod(total_sec // 60, 60)
        return (
            f"당신은 하루 학습 종합 분석 AI입니다. 아래 데이터를 분석하고 한국어 피드백을 JSON으로 반환하세요.\n\n"
            f"학습 데이터:\n"
            f"- 계획 {planned}개 중 {completed}개 완료 (실행률 {exec_rate}%)\n"
            f"- 완료 세션 {len(ended)}개, 총 학습 {hours}시간 {mins}분\n\n"
            f'다음 JSON 형식으로만 응답하세요 (다른 텍스트 없이):\n'
            f'{{"execution_summary": "달성률 요약 1문장", "pattern_analysis": "집중도 패턴 분석 1-2문장", "tomorrow_suggestion": "내일을 위한 제안 1문장"}}'
        )

    raise ValidationError(f"알 수 없는 feedback_type: {feedback_type}")


async def generate(feedback_type: str, context: dict) -> dict:
    if not settings.anthropic_api_key:
        raise AiNotConfigured()

    prompt = _build_prompt(feedback_type, context)

    try:
        from anthropic import AsyncAnthropic
        client = AsyncAnthropic(api_key=settings.anthropic_api_key)
        message = await client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=512,
            messages=[{"role": "user", "content": prompt}],
        )
        return _parse_json(message.content[0].text)
    except (AiNotConfigured, ValidationError):
        raise
    except Exception as e:
        raise AiServiceUnavailable(str(e))
