import os

os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key")
os.environ.setdefault("SESSION_SERVICE_URL", "http://session-service:8003")
os.environ.setdefault("EXECUTION_SERVICE_URL", "http://execution-service:8004")
os.environ.setdefault("AI_SERVICE_URL", "http://ai-service:8010")

from unittest.mock import patch, AsyncMock
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.core.security import get_current_user, get_raw_token
from app.core.exceptions import DashboardServiceUnavailable

app.dependency_overrides[get_current_user] = lambda: 1
app.dependency_overrides[get_raw_token] = lambda: "mock-token"


@pytest.fixture
def client():
    return TestClient(app)


def test_get_execution_rate_success(client):
    mock_data = {"date": "2026-07-07", "execution_rate": 75.0}
    with patch("app.clients.execution_client.get_execution_rate", new_callable=AsyncMock, return_value=mock_data):
        res = client.get("/dashboard/execution-rate?target_date=2026-07-07")
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert body["data"]["execution_rate"] == 75.0
    assert body["data"]["user_id"] == 1


def test_get_execution_rate_service_unavailable(client):
    with patch(
        "app.clients.execution_client.get_execution_rate",
        new_callable=AsyncMock,
        side_effect=DashboardServiceUnavailable("execution"),
    ):
        res = client.get("/dashboard/execution-rate?target_date=2026-07-07")
    assert res.status_code == 503
    body = res.json()
    assert body["success"] is False
    assert body["error"]["code"] == "DASHBOARD_SERVICE_UNAVAILABLE"


def test_get_activity_stats_success(client):
    mock_sessions = [
        {"total_study_seconds": 3600},
        {"total_study_seconds": 1800},
    ]
    with patch("app.clients.session_client.get_sessions", new_callable=AsyncMock, return_value=mock_sessions):
        res = client.get("/dashboard/activity-stats")
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert body["data"]["total_study_seconds"] == 5400
    assert body["data"]["session_count"] == 2
    assert body["data"]["average_study_seconds"] == 2700.0


def test_get_activity_stats_service_unavailable(client):
    with patch(
        "app.clients.session_client.get_sessions",
        new_callable=AsyncMock,
        side_effect=DashboardServiceUnavailable("session"),
    ):
        res = client.get("/dashboard/activity-stats")
    assert res.status_code == 503
    body = res.json()
    assert body["success"] is False
    assert body["error"]["code"] == "DASHBOARD_SERVICE_UNAVAILABLE"


def test_get_pattern_success(client):
    mock_cv_data = {"pattern_summary": "집중력이 오전에 높고 오후에 낮습니다."}
    with patch("app.clients.ai_client.get_cv_summary", new_callable=AsyncMock, return_value=mock_cv_data):
        res = client.get("/dashboard/pattern")
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert body["data"]["pattern_summary"] == "집중력이 오전에 높고 오후에 낮습니다."


def test_get_pattern_service_unavailable(client):
    with patch(
        "app.clients.ai_client.get_cv_summary",
        new_callable=AsyncMock,
        side_effect=DashboardServiceUnavailable("ai"),
    ):
        res = client.get("/dashboard/pattern")
    assert res.status_code == 503
    body = res.json()
    assert body["success"] is False
    assert body["error"]["code"] == "DASHBOARD_SERVICE_UNAVAILABLE"
