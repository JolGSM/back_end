"""Real end-to-end flow tests with real JWT auth. Only the outbound calendar/session HTTP clients are mocked."""
import os

os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key")
os.environ.setdefault("CALENDAR_SERVICE_URL", "http://calendar-service:8002")
os.environ.setdefault("SESSION_SERVICE_URL", "http://session-service:8003")

from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient
from jose import jwt

from app.core.config import settings
from app.core.exceptions import ExecutionServiceUnavailable
from app.clients import calendar_client, session_client
from app.main import app
from app.services.execution_service import KST


def raw(uid=1, **extra):
    return jwt.encode({"exp": 4102444800, "user_id": uid, **extra}, settings.jwt_secret_key, algorithm="HS256")


@pytest.fixture
def env(monkeypatch):
    saved = dict(app.dependency_overrides)  # other modules install global auth mocks at import
    app.dependency_overrides.clear()
    cal = AsyncMock(return_value=[])
    ses = AsyncMock(return_value=[])
    monkeypatch.setattr(calendar_client, "get_events_by_date", cal)
    monkeypatch.setattr(session_client, "get_sessions", ses)
    yield TestClient(app), cal, ses
    app.dependency_overrides.clear()
    app.dependency_overrides.update(saved)


def get(c, date=None, uid=1):
    params = {"date": date} if date else {}
    return c.get("/executions", params=params, headers={"Authorization": f"Bearer {raw(uid)}"})


def test_auth(env):
    c, *_ = env
    assert c.get("/executions").status_code == 401
    assert c.get("/executions", headers={"Authorization": f"Bearer {raw(1, type='refresh')}"}).status_code == 401


def test_rate_counts_completed_events_not_sessions(env):
    c, cal, ses = env
    cal.return_value = [{"event_id": 1, "completed": True}, {"event_id": 2, "completed": True},
                        {"event_id": 3, "completed": False}]
    ses.return_value = [{"status": "ended"}] * 5  # 세션이 아무리 많아도 비율에 영향 없음
    d = get(c, "2026-07-08").json()["data"]
    assert d == {"user_id": 1, "date": "2026-07-08", "planned_count": 3, "completed_count": 2, "execution_rate": 66.67}
    assert cal.await_args.args[0] == "2026-07-08" and cal.await_args.args[1] == raw()
    ses.assert_not_awaited()


def test_no_completed_events_is_zero_even_with_sessions(env):
    c, cal, ses = env
    cal.return_value = [{"event_id": 1}, {"event_id": 2}]
    ses.return_value = [{"status": "ended"}]
    assert get(c, "2026-07-08").json()["data"]["execution_rate"] == 0.0


def test_zero_planned_is_zero_rate(env):
    c, cal, ses = env
    d = get(c, "2026-07-08").json()["data"]
    assert d["planned_count"] == 0 and d["execution_rate"] == 0.0 and d["completed_count"] == 0


def test_all_completed_is_100(env):
    c, cal, ses = env
    cal.return_value = [{"event_id": 1, "completed": True}]
    assert get(c, "2026-07-08").json()["data"]["execution_rate"] == 100.0


def test_default_date_is_kst_today(env):
    c, cal, ses = env
    before = datetime.now(KST).date()
    d = get(c).json()["data"]
    after = datetime.now(KST).date()
    assert d["date"] in (before.isoformat(), after.isoformat())
    assert cal.await_args.args[0] in (before.isoformat(), after.isoformat())


def test_bad_date_422(env):
    c, *_ = env
    assert get(c, "not-a-date").status_code == 422


def test_calendar_failure_maps_to_error_envelope(env):
    c, cal, ses = env
    cal.side_effect = ExecutionServiceUnavailable("calendar")
    r = get(c, "2026-07-08")
    assert r.status_code == 503 and r.json()["success"] is False
