import os

os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key")
os.environ.setdefault("CALENDAR_SERVICE_URL", "http://calendar-service:8002")
os.environ.setdefault("SESSION_SERVICE_URL", "http://session-service:8003")

from unittest.mock import patch, AsyncMock
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.core.security import get_current_user, get_raw_token
from app.core.exceptions import ExecutionServiceUnavailable

app.dependency_overrides[get_current_user] = lambda: 1
app.dependency_overrides[get_raw_token] = lambda: "mock-token"


@pytest.fixture
def client():
    return TestClient(app)


def test_get_execution_rate_success(client):
    mock_events = [{"event_id": 1}, {"event_id": 2}]
    mock_sessions = [
        {"status": "ended", "started_at": "2026-07-08T09:00:00"},
        {"status": "in_progress", "started_at": "2026-07-08T10:00:00"},
    ]
    with patch("app.clients.calendar_client.get_events_by_date", new_callable=AsyncMock, return_value=mock_events), \
         patch("app.clients.session_client.get_sessions", new_callable=AsyncMock, return_value=mock_sessions):
        res = client.get("/executions?date=2026-07-08")
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert body["data"]["planned_count"] == 2
    assert body["data"]["completed_count"] == 1
    assert body["data"]["execution_rate"] == 50.0


def test_get_execution_rate_no_events(client):
    with patch("app.clients.calendar_client.get_events_by_date", new_callable=AsyncMock, return_value=[]), \
         patch("app.clients.session_client.get_sessions", new_callable=AsyncMock, return_value=[]):
        res = client.get("/executions?date=2026-07-08")
    assert res.status_code == 200
    body = res.json()
    assert body["data"]["planned_count"] == 0
    assert body["data"]["completed_count"] == 0
    assert body["data"]["execution_rate"] == 0.0


def test_get_execution_rate_calendar_unavailable(client):
    with patch("app.clients.calendar_client.get_events_by_date", new_callable=AsyncMock, side_effect=ExecutionServiceUnavailable("calendar")):
        res = client.get("/executions?date=2026-07-08")
    assert res.status_code == 503
    body = res.json()
    assert body["success"] is False
    assert body["error"]["code"] == "EXECUTION_SERVICE_UNAVAILABLE"


def test_get_execution_rate_session_unavailable(client):
    with patch("app.clients.calendar_client.get_events_by_date", new_callable=AsyncMock, return_value=[]), \
         patch("app.clients.session_client.get_sessions", new_callable=AsyncMock, side_effect=ExecutionServiceUnavailable("session")):
        res = client.get("/executions?date=2026-07-08")
    assert res.status_code == 503


def test_get_execution_rate_default_date(client):
    with patch("app.clients.calendar_client.get_events_by_date", new_callable=AsyncMock, return_value=[]) as mock_cal, \
         patch("app.clients.session_client.get_sessions", new_callable=AsyncMock, return_value=[]):
        res = client.get("/executions")
    assert res.status_code == 200
    from datetime import datetime
    from app.services.execution_service import KST
    assert res.json()["data"]["date"] == str(datetime.now(KST).date())


# --- ExecutionService 단위 테스트 ---

from datetime import date
from app.services.execution_service import ExecutionService


def test_service_filters_by_date():
    svc = ExecutionService()
    sessions = [
        {"status": "ended", "started_at": "2026-07-08T09:00:00"},
        {"status": "ended", "started_at": "2026-07-07T10:00:00"},  # 다른 날짜 (KST 07-07)
    ]
    result = svc.calculate_execution_rate(1, date(2026, 7, 8), [{}], sessions)
    assert result["completed_count"] == 1


def test_service_filters_with_timezone():
    svc = ExecutionService()
    sessions = [
        {"status": "ended", "started_at": "2026-07-08T09:00:00+00:00"},
        {"status": "ended", "started_at": "2026-07-07T23:00:00+09:00"},  # KST 기준 2026-07-07
    ]
    result = svc.calculate_execution_rate(1, date(2026, 7, 8), [{}], sessions)
    assert result["completed_count"] == 1


def test_service_missing_started_at():
    svc = ExecutionService()
    sessions = [{"status": "ended"}]  # started_at 없음
    result = svc.calculate_execution_rate(1, date(2026, 7, 8), [{}], sessions)
    assert result["completed_count"] == 0


def test_execution_rate_capped_and_kst_date(client):
    events = [{"event_id": 1}]
    sessions = [
        # 2026-07-07T16:00Z == 2026-07-08 01:00 KST
        {"status": "ended", "started_at": "2026-07-07T16:00:00+00:00"},
        {"status": "ended", "started_at": "2026-07-08T01:00:00+00:00"},
    ]
    with patch("app.clients.calendar_client.get_events_by_date", new_callable=AsyncMock, return_value=events), \
         patch("app.clients.session_client.get_sessions", new_callable=AsyncMock, return_value=sessions):
        res = client.get("/executions?date=2026-07-08")
    assert res.json()["data"]["completed_count"] == 2
    assert res.json()["data"]["execution_rate"] == 100.0


def test_execution_rate_capped_and_kst_date():
    sessions = [
        {"status": "ended", "started_at": "2026-07-07T16:00:00+00:00"},  # 07-08 01:00 KST
        {"status": "ended", "started_at": "2026-07-08T01:00:00+00:00"},
    ]
    result = ExecutionService().calculate_execution_rate(1, date(2026, 7, 8), [{}], sessions)
    assert result["completed_count"] == 2
    assert result["execution_rate"] == 100.0
