"""Real end-to-end flow tests: router -> service -> repository -> SQLAlchemy -> SQLite."""
import os

os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key")
os.environ.setdefault("DATABASE_URL", "mysql+pymysql://placeholder:placeholder@localhost/test")

from datetime import datetime, timezone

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
from app.models.calendar_event import CalendarEvent  # noqa: F401


def tok(uid):
    return {"Authorization": "Bearer " + jwt.encode({"exp": 4102444800, "user_id": uid}, settings.jwt_secret_key, algorithm="HS256")}


@pytest.fixture
def c():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    Local = sessionmaker(bind=engine, autocommit=False, autoflush=False)

    def _db():
        db = Local()
        try:
            yield db
        finally:
            db.close()

    saved = dict(app.dependency_overrides)
    app.dependency_overrides.clear()
    app.dependency_overrides[get_db] = _db
    yield TestClient(app)
    app.dependency_overrides.clear()
    app.dependency_overrides.update(saved)


def mk(c, uid=1, title="t", start="2026-03-10T09:00:00Z", end="2026-03-10T10:00:00Z", **kw):
    return c.post("/calendar/events", headers=tok(uid), json={"title": title, "start_at": start, "end_at": end, **kw})


def instant(s):
    d = datetime.fromisoformat(s.replace("Z", "+00:00"))
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def test_no_token_401(c):
    assert c.get("/calendar/events").status_code == 401


def test_crud_flow(c):
    h = tok(1)
    r = mk(c, description="d")
    assert r.status_code == 201
    ev = r.json()["data"]
    eid = ev["event_id"]
    assert ev["user_id"] == 1 and ev["description"] == "d"

    assert c.get(f"/calendar/events/{eid}", headers=h).json()["data"]["title"] == "t"
    assert len(c.get("/calendar/events", headers=h).json()["data"]) == 1

    r = c.patch(f"/calendar/events/{eid}", headers=h, json={"title": "new", "end_at": "2026-03-10T11:00:00Z"})
    assert r.status_code == 200
    d = r.json()["data"]
    assert d["title"] == "new" and instant(d["end_at"]) == datetime(2026, 3, 10, 20, tzinfo=timezone.utc)  # 11:00Z == 20:00 KST

    assert c.delete(f"/calendar/events/{eid}", headers=h).status_code == 200
    assert c.get(f"/calendar/events/{eid}", headers=h).status_code == 404
    assert c.delete(f"/calendar/events/{eid}", headers=h).status_code == 404


def test_list_by_date(c):
    h = tok(1)
    mk(c, title="a", start="2026-03-10T09:00:00Z", end="2026-03-10T10:00:00Z")
    mk(c, title="b", start="2026-03-11T09:00:00Z", end="2026-03-11T10:00:00Z")
    r = c.get("/calendar/events?date=2026-03-10", headers=h).json()["data"]
    assert [e["title"] for e in r] == ["a"]
    assert c.get("/calendar/events?date=2026-03-12", headers=h).json()["data"] == []
    assert c.get("/calendar/events?date=garbage", headers=h).status_code == 422


def test_validation(c):
    assert mk(c, start="2026-03-10T10:00:00Z", end="2026-03-10T10:00:00Z").status_code == 422
    assert mk(c, start="2026-03-10T11:00:00Z", end="2026-03-10T10:00:00Z").status_code == 422
    assert mk(c, title="").status_code == 422
    assert mk(c, title="x" * 201).status_code == 422


def test_patch_range_validation_against_existing(c):
    h = tok(1)
    eid = mk(c).json()["data"]["event_id"]
    # only start moved past stored end -> 400
    r = c.patch(f"/calendar/events/{eid}", headers=h, json={"start_at": "2026-03-10T12:00:00Z"})
    assert r.status_code == 400 and r.json()["error"]["code"] == "CALENDAR_INVALID_RANGE"
    # only end moved before stored start -> 400
    r = c.patch(f"/calendar/events/{eid}", headers=h, json={"end_at": "2026-03-10T08:00:00Z"})
    assert r.status_code == 400
    # both inverted -> 422 from schema
    r = c.patch(f"/calendar/events/{eid}", headers=h,
                json={"start_at": "2026-03-10T12:00:00Z", "end_at": "2026-03-10T11:00:00Z"})
    assert r.status_code == 422
    # unchanged after failed patches
    d = c.get(f"/calendar/events/{eid}", headers=h).json()["data"]
    assert instant(d["start_at"]) == datetime(2026, 3, 10, 18, tzinfo=timezone.utc)  # 09:00Z == 18:00 KST


def test_other_user_403_and_list_isolation(c):
    eid = mk(c, uid=1).json()["data"]["event_id"]
    h2 = tok(2)
    assert c.get(f"/calendar/events/{eid}", headers=h2).status_code == 403
    assert c.patch(f"/calendar/events/{eid}", headers=h2, json={"title": "x"}).status_code == 403
    assert c.delete(f"/calendar/events/{eid}", headers=h2).status_code == 403
    assert c.get("/calendar/events", headers=h2).json()["data"] == []
    assert c.get(f"/calendar/events/{eid}", headers=tok(1)).status_code == 200


def test_naive_input_does_not_500_and_patch_mix(c):
    h = tok(1)
    r = mk(c, start="2026-03-10T09:00:00", end="2026-03-10T10:00:00")
    assert r.status_code == 201
    eid = r.json()["data"]["event_id"]
    # naive stored, aware patch -> must not TypeError
    r = c.patch(f"/calendar/events/{eid}", headers=h, json={"end_at": "2026-03-10T12:00:00+00:00"})
    assert r.status_code == 200
    r = c.patch(f"/calendar/events/{eid}", headers=h, json={"start_at": "2026-03-10T13:00:00+00:00"})
    assert r.status_code == 400


def test_utc_aware_input_roundtrips_as_kst_wall_clock(c):
    d = mk(c).json()["data"]  # 09:00Z == 18:00 KST
    assert instant(d["start_at"]) == datetime(2026, 3, 10, 18, tzinfo=timezone.utc)


# 규칙: 프론트는 offset 없는 KST 시계 시각을 주고받는다. offset 이 있는 입력은 KST 시계 시각으로 저장한다.
def test_offset_aware_input_stored_as_kst_wall_clock(c):
    d = mk(c, start="2026-03-10T09:00:00Z", end="2026-03-10T10:00:00Z").json()["data"]
    got = c.get(f"/calendar/events/{d['event_id']}", headers=tok(1)).json()["data"]
    assert got["start_at"].startswith("2026-03-10T18:00")  # 09:00Z == 18:00 KST


def test_offset_aware_input_listed_under_kst_date(c):
    # 2026-07-08T16:00Z == 2026-07-09 01:00 KST
    mk(c, start="2026-07-08T16:00:00Z", end="2026-07-08T17:00:00Z")
    assert len(c.get("/calendar/events?date=2026-07-09", headers=tok(1)).json()["data"]) == 1
    assert c.get("/calendar/events?date=2026-07-08", headers=tok(1)).json()["data"] == []


def test_naive_input_is_kept_as_is(c):
    d = mk(c, start="2026-03-10T18:00:00", end="2026-03-10T19:00:00").json()["data"]
    assert d["start_at"].startswith("2026-03-10T18:00")


def test_goal_priority_completed_are_saved_and_returned(c):
    r = mk(c, goal_minutes=90, priority="높음")
    assert r.status_code == 201
    d = r.json()["data"]
    assert (d["goal_minutes"], d["priority"], d["completed"]) == (90, "높음", False)
    eid = d["event_id"]
    got = c.get(f"/calendar/events/{eid}", headers=tok(1)).json()["data"]
    assert (got["goal_minutes"], got["priority"]) == (90, "높음")
    p = c.patch(f"/calendar/events/{eid}", headers=tok(1), json={"completed": True}).json()["data"]
    assert p["completed"] is True and p["goal_minutes"] == 90
    p = c.patch(f"/calendar/events/{eid}", headers=tok(1), json={"completed": False}).json()["data"]
    assert p["completed"] is False


def test_defaults_and_validation_for_new_fields(c):
    d = mk(c).json()["data"]
    assert (d["goal_minutes"], d["priority"], d["completed"]) == (None, "보통", False)
    assert mk(c, priority="엄청").status_code == 422
    assert mk(c, goal_minutes=0).status_code == 422
