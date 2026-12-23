import os

os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key")
os.environ.setdefault("DATABASE_URL", "mysql+pymysql://placeholder:placeholder@localhost/test")
os.environ.setdefault("AI_SERVER_URL", "http://llm-server:8011")

from unittest.mock import patch, MagicMock, AsyncMock
import pytest
from datetime import datetime, timezone
from fastapi.testclient import TestClient

from app.main import app
from app.core.security import get_current_user, get_raw_token
from app.db.session import get_db
from app.models.cv_event import CvEvent
from app.models.llm_feedback import LlmFeedback

NOW = datetime.now(timezone.utc)

app.dependency_overrides[get_current_user] = lambda: 1
app.dependency_overrides[get_raw_token] = lambda: "test-token"
app.dependency_overrides[get_db] = lambda: MagicMock()


def make_cv_event(**kwargs):
    defaults = {
        "id": 1, "session_id": 10, "user_id": 1,
        "event_type": "drowsy", "start_time": NOW, "end_time": NOW,
        "duration_seconds": 120, "created_at": NOW,
    }
    defaults.update(kwargs)
    e = MagicMock(spec=CvEvent)
    for k, v in defaults.items():
        setattr(e, k, v)
    return e


def make_feedback(**kwargs):
    import json
    defaults = {
        "feedback_id": 1, "user_id": 1, "feedback_type": "schedule",
        "status": "completed", "content": json.dumps({"summary": "테스트", "suggestions": []}),
        "ref_date": None, "ref_session_id": None, "created_at": NOW,
    }
    defaults.update(kwargs)
    fb = MagicMock(spec=LlmFeedback)
    for k, v in defaults.items():
        setattr(fb, k, v)
    return fb


@pytest.fixture
def client():
    return TestClient(app)


# ── CV 테스트 ──────────────────────────────────────────

def test_record_cv_event_success(client):
    event = make_cv_event()
    with patch("app.services.cv_service.CvRepository") as MockRepo, \
         patch("app.clients.session_client.get_session", new_callable=AsyncMock, return_value={}):
        MockRepo.return_value.create.return_value = event
        res = client.post("/ai/cv/sessions/10/events", json={
            "event_type": "drowsy",
            "start_time": NOW.isoformat(),
            "end_time": (NOW.replace(second=NOW.second + 1) if NOW.second < 59
                         else NOW.replace(minute=NOW.minute + 1, second=0)).isoformat(),
        })
    assert res.status_code == 201
    body = res.json()
    assert body["success"] is True
    assert body["data"]["event_type"] == "drowsy"


def test_get_session_cv_summary_success(client):
    events = [
        make_cv_event(event_type="drowsy", duration_seconds=60),
        make_cv_event(event_type="drowsy", duration_seconds=90),
        make_cv_event(event_type="distraction", duration_seconds=30),
    ]
    with patch("app.services.cv_service.CvRepository") as MockRepo:
        MockRepo.return_value.get_by_session.return_value = events
        res = client.get("/ai/cv/sessions/10/summary")
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert body["data"]["drowsy_count"] == 2
    assert body["data"]["total_drowsy_seconds"] == 150
    assert body["data"]["distraction_count"] == 1


def test_get_user_cv_summary_success(client):
    with patch("app.services.cv_service.CvRepository") as MockRepo:
        MockRepo.return_value.get_by_user.return_value = []
        res = client.get("/ai/cv/users/1/summary")
    assert res.status_code == 200
    assert res.json()["data"]["drowsy_count"] == 0


def test_get_other_user_cv_summary_forbidden(client):
    res = client.get("/ai/cv/users/2/summary")
    assert res.status_code == 403


def test_record_cv_event_foreign_session_rejected(client):
    from app.core.exceptions import AiServiceUnavailable
    with patch("app.clients.session_client.get_session", new_callable=AsyncMock,
               side_effect=AiServiceUnavailable("x")):
        res = client.post("/ai/cv/sessions/99/events", json={
            "event_type": "drowsy",
            "start_time": "2026-07-08T09:00:00", "end_time": "2026-07-08T10:00:00"})
    assert res.status_code == 503


def test_request_generate_bad_response_is_503():
    import asyncio, httpx
    from app.clients import ai_client
    from app.core.config import settings
    from app.core.exceptions import AiServiceUnavailable
    handler = lambda req: httpx.Response(200, json={"data": {}})
    real = httpx.AsyncClient
    with patch.object(settings, "ai_server_url", "http://llm"), \
         patch("app.clients.ai_client.httpx.AsyncClient",
               lambda **kw: real(transport=httpx.MockTransport(handler))):
        with pytest.raises(AiServiceUnavailable):
            asyncio.run(ai_client.request_generate("daily", {}, "t"))


def test_request_generate_unconfigured_is_503():
    import asyncio
    from app.clients import ai_client
    from app.core.config import settings
    from app.core.exceptions import AiServiceUnavailable
    with patch.object(settings, "ai_server_url", ""):
        with pytest.raises(AiServiceUnavailable):
            asyncio.run(ai_client.request_generate("daily", {}, "t"))


def test_feedback_history_invalid_type(client):
    assert client.get("/ai/llm/feedback?type=x").status_code == 422


def test_cv_event_invalid_time_range(client):
    res = client.post("/ai/cv/sessions/10/events", json={
        "event_type": "drowsy",
        "start_time": "2026-07-08T10:00:00",
        "end_time": "2026-07-08T09:00:00",
    })
    assert res.status_code == 422


# ── LLM 테스트 ───────────────────────────────────────

def test_get_feedback_history_success(client):
    fb = make_feedback()
    with patch("app.services.llm_service.LlmRepository") as MockRepo:
        MockRepo.return_value.get_by_user_paginated.return_value = ([fb], 1)
        res = client.get("/ai/llm/feedback?page=1&size=10")
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert body["data"]["total"] == 1


def test_get_feedback_history_with_type_filter(client):
    with patch("app.services.llm_service.LlmRepository") as MockRepo:
        MockRepo.return_value.get_by_user_paginated.return_value = ([], 0)
        res = client.get("/ai/llm/feedback?type=session&page=1&size=10")
    assert res.status_code == 200
    assert res.json()["data"]["total"] == 0


def test_schedule_feedback_success(client):
    fb = make_feedback(feedback_type="schedule",
                       content='{"summary": "일정 요약", "suggestions": ["제안"]}')
    with patch("app.clients.calendar_client.get_events_by_date", new_callable=AsyncMock, return_value=[]), \
         patch("app.clients.ai_client.request_generate", new_callable=AsyncMock,
               return_value={"summary": "일정 요약", "suggestions": ["제안"]}), \
         patch("app.services.llm_service.LlmRepository") as MockRepo:
        MockRepo.return_value.create.return_value = fb
        res = client.post("/ai/llm/feedback/schedule", json={"date": "2026-07-10"})
    assert res.status_code == 200
    assert res.json()["data"]["content"]["summary"] == "일정 요약"


def test_session_feedback_cached(client):
    import json
    fb = make_feedback(
        feedback_type="session",
        content=json.dumps({"summary": "캐시 응답", "analysis": "분석", "advice": "조언"}),
    )
    with patch("app.clients.session_client.get_session", new_callable=AsyncMock,
               return_value={"session_id": 10, "total_study_seconds": 3600}), \
         patch("app.services.llm_service.LlmRepository") as MockRepo:
        MockRepo.return_value.get_by_session.return_value = fb
        res = client.get("/ai/llm/feedback/session/10")
    assert res.status_code == 200
    assert res.json()["data"]["content"]["summary"] == "캐시 응답"


def test_daily_feedback_success(client):
    import json
    fb = make_feedback(
        feedback_type="daily",
        content=json.dumps({"execution_summary": "요약", "pattern_analysis": "패턴", "tomorrow_suggestion": "제안"}),
    )
    with patch("app.clients.session_client.get_sessions", new_callable=AsyncMock, return_value=[]), \
         patch("app.clients.execution_client.get_execution_rate", new_callable=AsyncMock,
               return_value={"planned_count": 3, "completed_count": 2, "execution_rate": 66.7}), \
         patch("app.clients.ai_client.request_generate", new_callable=AsyncMock,
               return_value={"execution_summary": "요약", "pattern_analysis": "패턴", "tomorrow_suggestion": "제안"}), \
         patch("app.services.llm_service.LlmRepository") as MockRepo:
        MockRepo.return_value.create.return_value = fb
        res = client.post("/ai/llm/feedback/daily", json={"date": "2026-07-10"})
    assert res.status_code == 200
    assert res.json()["data"]["content"]["execution_summary"] == "요약"


# ---- QA 보고서 반영: 피드백 시간대·범위·세션 상태·호출 제한 ----

def test_to_kst_converts_utc_session_times():
    from app.services.llm_service import to_kst
    out = to_kst({"started_at": "2026-07-10T08:00:00+00:00", "ended_at": "2026-07-10T09:30:00Z", "total_study_seconds": 5400})
    assert out["started_at"] == "2026-07-10T17:00:00+09:00"
    assert out["ended_at"] == "2026-07-10T18:30:00+09:00"
    assert out["total_study_seconds"] == 5400


def test_session_kst_date_uses_korean_day():
    from app.services.llm_service import session_kst_date
    # UTC 15:30 은 한국 시간으로 다음 날 00:30
    assert str(session_kst_date({"ended_at": "2026-07-10T15:30:00+00:00"})) == "2026-07-11"


def test_daily_feedback_sends_only_that_days_sessions_in_kst(client):
    sent = {}

    async def fake_generate(kind, context, token):
        sent.update(context)
        return {"execution_summary": "a", "pattern_analysis": "b", "tomorrow_suggestion": "c"}

    sessions = [
        {"session_id": 1, "status": "ended", "started_at": "2026-07-09T01:00:00+00:00", "ended_at": "2026-07-09T02:00:00+00:00"},
        {"session_id": 2, "status": "ended", "started_at": "2026-07-10T00:00:00+00:00", "ended_at": "2026-07-10T01:00:00+00:00"},
    ]
    with patch("app.clients.session_client.get_sessions", new_callable=AsyncMock, return_value=sessions), \
         patch("app.clients.execution_client.get_execution_rate", new_callable=AsyncMock, return_value={}), \
         patch("app.clients.ai_client.request_generate", side_effect=fake_generate), \
         patch("app.services.llm_service.LlmRepository") as MockRepo:
        MockRepo.return_value.create.return_value = make_feedback(
            feedback_type="daily", content='{"execution_summary": "a", "pattern_analysis": "b", "tomorrow_suggestion": "c"}')
        res = client.post("/ai/llm/feedback/daily", json={"date": "2026-07-10"})
    assert res.status_code == 200
    assert [s["session_id"] for s in sent["sessions"]] == [2]
    assert sent["sessions"][0]["started_at"] == "2026-07-10T09:00:00+09:00"


def test_session_feedback_for_unfinished_session_is_409(client):
    with patch("app.clients.session_client.get_session", new_callable=AsyncMock,
               return_value={"session_id": 10, "status": "in_progress"}), \
         patch("app.clients.ai_client.request_generate", new_callable=AsyncMock) as gen, \
         patch("app.services.llm_service.LlmRepository") as MockRepo:
        MockRepo.return_value.get_by_session.return_value = None
        res = client.get("/ai/llm/feedback/session/10")
    assert res.status_code == 409
    assert res.json()["error"]["code"] == "FEEDBACK_SESSION_NOT_ENDED"
    gen.assert_not_called()


def test_feedback_generation_is_rate_limited(client):
    from app.routers import llm
    llm.feedback_calls.clear()
    with patch("app.clients.calendar_client.get_events_by_date", new_callable=AsyncMock, return_value=[]), \
         patch("app.clients.ai_client.request_generate", new_callable=AsyncMock,
               return_value={"summary": "s", "suggestions": []}), \
         patch("app.services.llm_service.LlmRepository") as MockRepo:
        MockRepo.return_value.create.return_value = make_feedback(
            feedback_type="schedule", content='{"summary": "s", "suggestions": []}')
        codes = [client.post("/ai/llm/feedback/schedule", json={"date": "2026-07-10"}).status_code
                 for _ in range(llm.FEEDBACK_LIMIT + 1)]
    llm.feedback_calls.clear()
    assert codes[:-1] == [200] * llm.FEEDBACK_LIMIT
    assert codes[-1] == 429
