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
        {"status": "ended", "total_study_seconds": 3600},
        {"status": "ended", "total_study_seconds": 1800},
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


def test_get_execution_rate_missing_target_date(client):
    res = client.get("/dashboard/execution-rate")
    assert res.status_code == 422


def test_get_activity_stats_empty_sessions(client):
    with patch("app.clients.session_client.get_sessions", new_callable=AsyncMock, return_value=[]):
        res = client.get("/dashboard/activity-stats")
    assert res.status_code == 200
    body = res.json()
    assert body["data"]["total_study_seconds"] == 0
    assert body["data"]["session_count"] == 0
    assert body["data"]["average_study_seconds"] == 0.0


# --- DashboardService 단위 테스트 ---

from app.services.dashboard_service import DashboardService, kst_today


def test_service_calculate_activity_stats_empty():
    svc = DashboardService()
    result = svc.calculate_activity_stats(1, [])
    assert result.total_study_seconds == 0
    assert result.session_count == 0
    assert result.average_study_seconds == 0.0


def test_service_calculate_activity_stats_averages():
    svc = DashboardService()
    sessions = [
        {"status": "ended", "total_study_seconds": 100},
        {"status": "ended", "total_study_seconds": 200},
        {"status": "in_progress", "total_study_seconds": 0},  # 미종료 세션은 제외
    ]
    result = svc.calculate_activity_stats(1, sessions)
    assert result.total_study_seconds == 300
    assert result.session_count == 2
    assert result.average_study_seconds == 150.0


def test_service_build_execution_rate_defaults():
    svc = DashboardService()
    result = svc.build_execution_rate(1, {})
    assert result.date == kst_today()  # 서비스는 KST 날짜를 쓴다 (CI 서버는 UTC 라 date.today() 와 어긋남)
    assert result.execution_rate == 0.0


def test_service_extract_pattern_missing_key():
    svc = DashboardService()
    result = svc.extract_pattern(1, {})
    assert result.pattern_summary == ""


def test_streak_uses_kst_dates():
    from app.services.dashboard_service import dashboard_service
    sessions = [
        {"status": "ended", "ended_at": "2026-07-07T16:00:00+00:00"},  # 07-08 KST
        {"status": "ended", "ended_at": "2026-07-07T10:00:00+00:00"},  # 07-07 KST
    ]
    r = dashboard_service.calculate_streak(1, sessions)
    assert r.longest_streak == 2
    assert str(r.last_session_date) == "2026-07-08"


def test_streak_uses_kst_dates():
    from app.services.dashboard_service import dashboard_service
    sessions = [
        {"status": "ended", "ended_at": "2026-07-07T16:00:00+00:00"},  # 07-08 KST
        {"status": "ended", "ended_at": "2026-07-07T10:00:00+00:00"},  # 07-07 KST
    ]
    r = dashboard_service.calculate_streak(1, sessions)
    assert r.longest_streak == 2
    assert str(r.last_session_date) == "2026-07-08"


def test_missing_token_returns_401():
    # 토큰이 없으면 403 이 아닌 401 이어야 프론트가 토큰 갱신/로그인 이동을 처리할 수 있다
    saved = app.dependency_overrides.pop(get_current_user)
    try:
        res = TestClient(app).get("/dashboard/activity-stats")
    finally:
        app.dependency_overrides[get_current_user] = saved
    assert res.status_code == 401


def test_healthz(client):
    assert client.get("/healthz").json() == {"status": "ok"}


def test_validation_and_not_found_use_error_envelope(client):
    res = client.get("/dashboard/execution-rate?date=not-a-date")
    assert res.status_code == 422
    assert res.json()["success"] is False and res.json()["error"]["code"] == "VALIDATION_ERROR"
    res = client.get("/no-such-route")
    assert res.status_code == 404
    assert res.json() == {"success": False, "error": {"code": "HTTP_404", "message": "Not Found"}}


def test_pattern_text_shows_seconds_under_a_minute():
    from app.services.dashboard_service import _pattern_text
    text = _pattern_text({"drowsy_count": 0, "distraction_count": 7, "total_distraction_seconds": 7})
    assert "7회(7초)" in text and "0분" not in text
    assert "1분 30초" in _pattern_text({"drowsy_count": 1, "total_drowsy_seconds": 90})
