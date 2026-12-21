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


def sess(started, status="ended"):
    return {"status": status, "started_at": started}


def test_auth(env):
    c, *_ = env
    assert c.get("/executions").status_code == 401
    assert c.get("/executions", headers={"Authorization": f"Bearer {raw(1, type='refresh')}"}).status_code == 401


def test_rate_basic_and_token_forwarded(env):
    c, cal, ses = env
    cal.return_value = [{"event_id": 1}, {"event_id": 2}, {"event_id": 3}]
    ses.return_value = [sess("2026-07-08T01:00:00+00:00"), sess("2026-07-08T02:00:00Z"),
                        sess("2026-07-08T03:00:00", "in_progress"), sess("2026-07-08T03:00:00", "paused")]
    r = get(c, "2026-07-08")
    assert r.status_code == 200
    d = r.json()["data"]
    assert d == {"user_id": 1, "date": "2026-07-08", "planned_count": 3, "completed_count": 2, "execution_rate": 66.67}
    cal.assert_awaited_once()
    assert cal.await_args.args[0] == "2026-07-08" and cal.await_args.args[1] == raw()
    assert ses.await_args.args[0] == raw()


def test_zero_planned_is_zero_rate(env):
    c, cal, ses = env
    ses.return_value = [sess("2026-07-08T01:00:00Z")]
    d = get(c, "2026-07-08").json()["data"]
    assert d["planned_count"] == 0 and d["execution_rate"] == 0.0 and d["completed_count"] == 1


def test_rate_capped_at_100(env):
    c, cal, ses = env
    cal.return_value = [{"event_id": 1}]
    ses.return_value = [sess("2026-07-08T01:00:00Z"), sess("2026-07-08T02:00:00Z"), sess("2026-07-08T03:00:00Z")]
    assert get(c, "2026-07-08").json()["data"]["execution_rate"] == 100.0


def test_kst_boundary_2330_utc_counts_next_kst_day(env):
    c, cal, ses = env
    cal.return_value = [{"event_id": 1}]
    ses.return_value = [sess("2026-07-08T23:30:00+00:00")]  # 08:30 KST on 07-09
    assert get(c, "2026-07-08").json()["data"]["completed_count"] == 0
    assert get(c, "2026-07-09").json()["data"]["completed_count"] == 1


@pytest.mark.parametrize("started,kst_day", [
    ("2026-07-08T14:59:59+00:00", "2026-07-08"),   # 23:59:59 KST
    ("2026-07-08T15:00:00+00:00", "2026-07-09"),   # 00:00:00 KST
    ("2026-07-08T15:00:00Z", "2026-07-09"),
    ("2026-07-09T00:00:00+09:00", "2026-07-09"),   # already KST
    ("2026-07-08T23:59:59+09:00", "2026-07-08"),
    ("2026-07-08T15:00:00", "2026-07-09"),         # naive is treated as UTC (session-service tz-restores to UTC)
])
def test_kst_boundaries_parametrized(env, started, kst_day):
    c, cal, ses = env
    ses.return_value = [sess(started)]
    assert get(c, kst_day).json()["data"]["completed_count"] == 1
    other = (datetime.fromisoformat(kst_day) + timedelta(days=1)).date().isoformat()
    assert get(c, other).json()["data"]["completed_count"] == 0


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


@pytest.mark.parametrize("which", ["calendar", "session"])
def test_upstream_failure_maps_to_error_envelope(env, which):
    c, cal, ses = env
    (cal if which == "calendar" else ses).side_effect = ExecutionServiceUnavailable(which)
    r = get(c, "2026-07-08")
    assert r.status_code == 503 and r.json()["success"] is False


def test_missing_or_garbage_started_at(env):
    c, cal, ses = env
    ses.return_value = [{"status": "ended"}, {"status": "ended", "started_at": None}, sess("2026-07-08T01:00:00Z")]
    assert get(c, "2026-07-08").json()["data"]["completed_count"] == 1
