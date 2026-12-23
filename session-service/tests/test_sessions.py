import os

os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key")
os.environ.setdefault("DATABASE_URL", "mysql+pymysql://placeholder:placeholder@localhost/test")
os.environ.setdefault("RABBITMQ_URL", "")

from unittest.mock import patch, MagicMock
import pytest
from datetime import datetime, timezone
from fastapi.testclient import TestClient

from app.main import app
from app.core.security import get_current_user
from app.db.session import get_db
from app.models.session import Session

NOW = datetime.now(timezone.utc)

app.dependency_overrides[get_current_user] = lambda: 1
app.dependency_overrides[get_db] = lambda: MagicMock()


def make_session(**kwargs):
    defaults = {
        "session_id": 10,
        "user_id": 1,
        "status": "in_progress",
        "started_at": NOW,
        "paused_at": None,
        "ended_at": None,
        "total_study_seconds": 0,
        "created_at": NOW,
    }
    defaults.update(kwargs)
    s = MagicMock(spec=Session)
    for k, v in defaults.items():
        setattr(s, k, v)
    return s


@pytest.fixture
def client():
    return TestClient(app)


def test_start_session_success(client):
    session = make_session()
    with patch("app.services.session_service.SessionRepository") as MockRepo:
        MockRepo.return_value.get_in_progress.return_value = None
        MockRepo.return_value.get_paused.return_value = None
        MockRepo.return_value.create.return_value = session
        res = client.post("/sessions")
    assert res.status_code == 201
    body = res.json()
    assert body["success"] is True
    assert body["data"]["status"] == "in_progress"


def test_start_session_conflict_when_already_in_progress(client):
    with patch("app.services.session_service.SessionRepository") as MockRepo:
        MockRepo.return_value.get_in_progress.return_value = make_session()
        MockRepo.return_value.get_paused.return_value = None
        res = client.post("/sessions")
    assert res.status_code == 409
    assert res.json()["error"]["code"] == "SESSION_ALREADY_IN_PROGRESS"


def test_pause_session_success(client):
    session = make_session(status="in_progress")
    paused = make_session(status="paused", paused_at=NOW, total_study_seconds=60)
    with patch("app.services.session_service.SessionRepository") as MockRepo:
        MockRepo.return_value.get_by_id.return_value = session
        MockRepo.return_value.update.return_value = paused
        res = client.post("/sessions/10/pause")
    assert res.status_code == 200
    assert res.json()["data"]["status"] == "paused"


def test_pause_session_fail_when_not_in_progress(client):
    session = make_session(status="paused")
    with patch("app.services.session_service.SessionRepository") as MockRepo:
        MockRepo.return_value.get_by_id.return_value = session
        res = client.post("/sessions/10/pause")
    assert res.status_code == 409
    assert res.json()["error"]["code"] == "SESSION_NOT_IN_PROGRESS"


def test_resume_session_success(client):
    session = make_session(status="paused")
    resumed = make_session(status="in_progress")
    with patch("app.services.session_service.SessionRepository") as MockRepo:
        MockRepo.return_value.get_by_id.return_value = session
        MockRepo.return_value.update.return_value = resumed
        res = client.post("/sessions/10/resume")
    assert res.status_code == 200
    assert res.json()["data"]["status"] == "in_progress"


def test_end_session_success(client):
    session = make_session(status="in_progress")
    ended = make_session(status="ended", ended_at=NOW, total_study_seconds=3600)
    with patch("app.services.session_service.SessionRepository") as MockRepo:
        MockRepo.return_value.get_by_id.return_value = session
        MockRepo.return_value.update.return_value = ended
        res = client.post("/sessions/10/end")
    assert res.status_code == 200
    assert res.json()["data"]["status"] == "ended"


def test_get_session_success(client):
    session = make_session()
    with patch("app.services.session_service.SessionRepository") as MockRepo:
        MockRepo.return_value.get_by_id.return_value = session
        res = client.get("/sessions/10")
    assert res.status_code == 200
    assert res.json()["data"]["session_id"] == 10


def test_get_session_fail_when_not_found(client):
    with patch("app.services.session_service.SessionRepository") as MockRepo:
        MockRepo.return_value.get_by_id.return_value = None
        res = client.get("/sessions/999")
    assert res.status_code == 404
    assert res.json()["error"]["code"] == "SESSION_NOT_FOUND"


def test_get_session_fail_when_forbidden(client):
    session = make_session(user_id=999)
    with patch("app.services.session_service.SessionRepository") as MockRepo:
        MockRepo.return_value.get_by_id.return_value = session
        res = client.get("/sessions/10")
    assert res.status_code == 403
    assert res.json()["error"]["code"] == "SESSION_FORBIDDEN"


def test_end_session_fail_when_already_ended(client):
    session = make_session(status="ended", ended_at=NOW)
    with patch("app.services.session_service.SessionRepository") as MockRepo:
        MockRepo.return_value.get_by_id.return_value = session
        res = client.post("/sessions/10/end")
    assert res.status_code == 409
    MockRepo.return_value.update.assert_not_called()


def test_pause_gives_no_credit_for_abandoned_or_negative_elapsed(client):
    from datetime import timedelta
    from app.services.session_service import MAX_SEGMENT_SECONDS
    for started, expected in [(NOW - timedelta(days=3), 0), (NOW - timedelta(seconds=MAX_SEGMENT_SECONDS - 60), MAX_SEGMENT_SECONDS - 60), (NOW + timedelta(hours=1), 0)]:
        session = make_session(status="in_progress", started_at=started)
        with patch("app.services.session_service.SessionRepository") as MockRepo:
            MockRepo.return_value.get_by_id.return_value = session
            MockRepo.return_value.update.return_value = make_session(status="paused")
            client.post("/sessions/10/pause")
        assert MockRepo.return_value.update.call_args.kwargs["total_study_seconds"] == expected


def test_utc_datetime_restores_tz():
    from app.models.session import UTCDateTime
    naive = datetime(2026, 1, 1, 12, 0)
    assert UTCDateTime().process_result_value(naive, None).tzinfo is timezone.utc
