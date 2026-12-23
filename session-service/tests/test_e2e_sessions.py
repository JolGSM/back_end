"""Real end-to-end flow tests: router -> service -> repository -> SQLAlchemy -> SQLite."""
import os

os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key")
os.environ.setdefault("DATABASE_URL", "mysql+pymysql://placeholder:placeholder@localhost/test")
os.environ.setdefault("RABBITMQ_URL", "")

from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from jose import jwt
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.core.security import get_current_user
from app.models.session import Session as SessionModel


def tok(uid, **extra):
    return {"Authorization": "Bearer " + jwt.encode({"exp": 4102444800, "user_id": uid, **extra}, settings.jwt_secret_key, algorithm="HS256")}


@pytest.fixture
def env():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    Local = sessionmaker(bind=engine, autocommit=False, autoflush=False)

    def _db():
        db = Local()
        try:
            yield db
        finally:
            db.close()

    saved = dict(app.dependency_overrides)  # other test modules install global mocks at import
    app.dependency_overrides.clear()
    app.dependency_overrides[get_db] = _db
    yield TestClient(app), Local
    app.dependency_overrides.clear()
    app.dependency_overrides.update(saved)


def backdate(Local, sid, **deltas):
    db = Local()
    s = db.get(SessionModel, sid)
    for k, v in deltas.items():
        setattr(s, k, getattr(s, k) - timedelta(seconds=v))
    db.commit()
    db.close()


def test_no_token_401(env):
    c, _ = env
    assert c.post("/sessions").status_code == 401


def test_refresh_token_rejected(env):
    c, _ = env
    assert c.post("/sessions", headers=tok(1, type="refresh")).status_code == 401


def test_full_lifecycle_and_elapsed_math(env):
    c, Local = env
    h = tok(1)
    r = c.post("/sessions", headers=h)
    assert r.status_code == 201
    s = r.json()["data"]
    sid = s["session_id"]
    assert s["status"] == "in_progress" and s["total_study_seconds"] == 0

    backdate(Local, sid, started_at=100)
    r = c.post(f"/sessions/{sid}/pause", headers=h)
    assert r.status_code == 200
    d = r.json()["data"]
    assert d["status"] == "paused" and d["paused_at"] is not None
    assert 100 <= d["total_study_seconds"] <= 102

    # pausing twice / ending-state mismatch
    assert c.post(f"/sessions/{sid}/pause", headers=h).status_code == 409

    r = c.post(f"/sessions/{sid}/resume", headers=h)
    assert r.json()["data"]["status"] == "in_progress"
    assert r.json()["data"]["paused_at"] is None
    assert c.post(f"/sessions/{sid}/resume", headers=h).status_code == 409

    backdate(Local, sid, started_at=50)
    r = c.post(f"/sessions/{sid}/end", headers=h)
    assert r.status_code == 200
    d = r.json()["data"]
    assert d["status"] == "ended" and d["ended_at"] is not None
    assert 150 <= d["total_study_seconds"] <= 154

    # tz-aware roundtrip through SQLite (the MySQL tz-drop bug class)
    assert d["started_at"].endswith("Z") or "+00:00" in d["started_at"]

    assert c.post(f"/sessions/{sid}/end", headers=h).status_code == 409
    assert c.post(f"/sessions/{sid}/pause", headers=h).status_code == 409
    assert c.post(f"/sessions/{sid}/resume", headers=h).status_code == 409

    got = c.get(f"/sessions/{sid}", headers=h).json()["data"]
    assert got["status"] == "ended"
    assert len(c.get("/sessions", headers=h).json()["data"]) == 1


def test_end_while_paused_keeps_total(env):
    c, Local = env
    h = tok(1)
    sid = c.post("/sessions", headers=h).json()["data"]["session_id"]
    backdate(Local, sid, started_at=30)
    c.post(f"/sessions/{sid}/pause", headers=h)
    d = c.post(f"/sessions/{sid}/end", headers=h).json()["data"]
    assert 30 <= d["total_study_seconds"] <= 32


def test_double_start_409_including_paused_then_ok_after_end(env):
    c, _ = env
    h = tok(1)
    sid = c.post("/sessions", headers=h).json()["data"]["session_id"]
    r = c.post("/sessions", headers=h)
    assert r.status_code == 409 and r.json()["error"]["code"] == "SESSION_ALREADY_IN_PROGRESS"
    c.post(f"/sessions/{sid}/pause", headers=h)
    assert c.post("/sessions", headers=h).status_code == 409
    c.post(f"/sessions/{sid}/end", headers=h)
    assert c.post("/sessions", headers=h).status_code == 201


def test_other_users_session_403_and_isolation(env):
    c, _ = env
    sid = c.post("/sessions", headers=tok(1)).json()["data"]["session_id"]
    h2 = tok(2)
    for path in ("pause", "resume", "end"):
        assert c.post(f"/sessions/{sid}/{path}", headers=h2).status_code == 403
    assert c.get(f"/sessions/{sid}", headers=h2).status_code == 403
    assert c.get("/sessions", headers=h2).json()["data"] == []
    # user 2 can start own session independently
    assert c.post("/sessions", headers=h2).status_code == 201


def test_not_found_404(env):
    c, _ = env
    assert c.get("/sessions/999", headers=tok(1)).status_code == 404
    assert c.post("/sessions/999/end", headers=tok(1)).status_code == 404


def test_abandoned_segment_earns_no_study_time(env):
    c, Local = env
    h = tok(1)
    sid = c.post("/sessions", headers=h).json()["data"]["session_id"]
    backdate(Local, sid, started_at=48 * 3600)
    d = c.post(f"/sessions/{sid}/end", headers=h).json()["data"]
    assert d["total_study_seconds"] == 0


def test_stale_in_progress_session_is_auto_ended_on_list_and_does_not_block_new_session(env):
    c, Local = env
    h = tok(1)
    sid = c.post("/sessions", headers=h).json()["data"]["session_id"]
    backdate(Local, sid, started_at=48 * 3600)
    listed = c.get("/sessions", headers=h).json()["data"]
    assert [(s["status"], s["total_study_seconds"]) for s in listed] == [("ended", 0)]
    assert listed[0]["ended_at"] is not None
    assert c.post("/sessions", headers=h).status_code == 201  # 방치 세션 때문에 새 세션이 막히지 않는다


def test_stale_paused_session_keeps_study_time_and_is_ended_on_start(env):
    c, Local = env
    h = tok(1)
    sid = c.post("/sessions", headers=h).json()["data"]["session_id"]
    backdate(Local, sid, started_at=3600)
    c.post(f"/sessions/{sid}/pause", headers=h)
    backdate(Local, sid, paused_at=30 * 3600)
    assert c.post("/sessions", headers=h).status_code == 201
    old = c.get(f"/sessions/{sid}", headers=h).json()["data"]
    assert old["status"] == "ended"
    assert 3590 <= old["total_study_seconds"] <= 3610  # 멈추기 전까지 공부한 시간은 남는다


def test_recent_session_is_not_auto_ended(env):
    c, Local = env
    h = tok(1)
    sid = c.post("/sessions", headers=h).json()["data"]["session_id"]
    backdate(Local, sid, started_at=11 * 3600)
    assert c.get(f"/sessions/{sid}", headers=h).json()["data"]["status"] == "in_progress"
