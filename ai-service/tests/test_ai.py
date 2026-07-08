import os

os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key")
os.environ.setdefault("DATABASE_URL", "mysql+pymysql://placeholder:placeholder@localhost/test")
os.environ.setdefault("ANTHROPIC_API_KEY", "")

from unittest.mock import patch, MagicMock, AsyncMock
import pytest
from datetime import datetime, timezone
from fastapi.testclient import TestClient

from app.main import app
from app.core.security import get_current_user
from app.db.session import get_db
from app.models.cv_event import CvEvent
from app.models.llm_feedback import LlmFeedback

NOW = datetime.now(timezone.utc)

app.dependency_overrides[get_current_user] = lambda: 1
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
        "status": "done", "content": json.dumps({"summary": "테스트", "suggestions": []}),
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
    with patch("app.services.cv_service.CvRepository") as MockRepo:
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


def test_cv_event_invalid_time_range(client):
    res = client.post("/ai/cv/sessions/10/events", json={
        "event_type": "drowsy",
        "start_time": "2026-07-08T10:00:00",
        "end_time": "2026-07-08T09:00:00",
    })
    assert res.status_code == 422
