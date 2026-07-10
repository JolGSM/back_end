import os

os.environ.setdefault("JWT_SECRET_KEY", "test-secret")
os.environ.setdefault("ANTHROPIC_API_KEY", "")

from unittest.mock import patch, AsyncMock
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.core.security import get_current_user

app.dependency_overrides[get_current_user] = lambda: 1


@pytest.fixture
def client():
    return TestClient(app)


def test_generate_schedule_success(client):
    mock_content = {"summary": "일정 요약", "suggestions": ["오전에 집중하세요"]}
    with patch("app.services.generate_service.generate", new_callable=AsyncMock, return_value=mock_content):
        res = client.post("/llm/generate", json={
            "feedback_type": "schedule",
            "context": {"calendar_events": [{"title": "수학", "start_at": "2026-07-10T09:00:00", "end_at": "2026-07-10T11:00:00"}]},
        })
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert body["data"]["content"]["summary"] == "일정 요약"


def test_generate_session_success(client):
    mock_content = {"summary": "세션 요약", "analysis": "집중도 분석", "advice": "조언"}
    with patch("app.services.generate_service.generate", new_callable=AsyncMock, return_value=mock_content):
        res = client.post("/llm/generate", json={
            "feedback_type": "session",
            "context": {
                "session": {"total_study_seconds": 3600},
                "cv_summary": {"drowsy_count": 1, "total_drowsy_seconds": 30,
                               "distraction_count": 2, "total_distraction_seconds": 60},
            },
        })
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert "analysis" in body["data"]["content"]


def test_generate_daily_success(client):
    mock_content = {"execution_summary": "달성 요약", "pattern_analysis": "패턴", "tomorrow_suggestion": "내일 제안"}
    with patch("app.services.generate_service.generate", new_callable=AsyncMock, return_value=mock_content):
        res = client.post("/llm/generate", json={
            "feedback_type": "daily",
            "context": {
                "sessions": [{"status": "ended", "total_study_seconds": 7200}],
                "execution": {"planned_count": 4, "completed_count": 3, "execution_rate": 75.0},
            },
        })
    assert res.status_code == 200
    assert res.json()["data"]["content"]["execution_summary"] == "달성 요약"
