import os

os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key")
os.environ.setdefault("DATABASE_URL", "mysql+pymysql://placeholder:placeholder@localhost/test")

from unittest.mock import patch, MagicMock
import pytest
from datetime import datetime, timezone, date, timedelta
from fastapi.testclient import TestClient

from app.main import app
from app.core.security import get_current_user
from app.db.session import get_db
from app.models.calendar_event import CalendarEvent

NOW = datetime.now(timezone.utc)
NOW_PLUS_1H = NOW + timedelta(hours=1)
TODAY = date.today()


def make_event(**kwargs):
    defaults = {
        "event_id": 1,
        "user_id": 1,
        "title": "테스트 일정",
        "description": None,
        "start_at": NOW,
        "end_at": NOW,
        "goal_minutes": None,
        "priority": "보통",
        "completed": False,
        "created_at": NOW,
        "updated_at": NOW,
    }
    defaults.update(kwargs)
    event = MagicMock(spec=CalendarEvent)
    for k, v in defaults.items():
        setattr(event, k, v)
    return event


app.dependency_overrides[get_current_user] = lambda: 1
app.dependency_overrides[get_db] = lambda: MagicMock()


@pytest.fixture
def client():
    return TestClient(app)

def test_create_event_success(client):
    event = make_event()
    with patch("app.services.calendar_service.CalendarRepository") as MockRepo:
        MockRepo.return_value.create.return_value = event
        res = client.post("/calendar/events", json={
            "title": "테스트 일정",
            "start_at": NOW.isoformat(),
            "end_at": NOW_PLUS_1H.isoformat(),
        })
    assert res.status_code == 201
    body = res.json()
    assert body["success"] is True
    assert body["data"]["title"] == "테스트 일정"


def test_create_event_fail_when_unauthenticated():
    app.dependency_overrides.pop(get_current_user, None)
    client = TestClient(app)
    res = client.post("/calendar/events", json={
        "title": "테스트 일정",
        "start_at": NOW.isoformat(),
        "end_at": NOW.isoformat(),
    })
    app.dependency_overrides[get_current_user] = lambda: 1
    assert res.status_code == 401


def test_get_events_success(client):
    events = [make_event(event_id=1), make_event(event_id=2, title="두번째 일정")]
    with patch("app.services.calendar_service.CalendarRepository") as MockRepo:
        MockRepo.return_value.get_by_user.return_value = events
        res = client.get("/calendar/events")
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert len(body["data"]) == 2


def test_get_events_with_date_filter(client):
    events = [make_event()]
    with patch("app.services.calendar_service.CalendarRepository") as MockRepo:
        MockRepo.return_value.get_by_user_and_date.return_value = events
        res = client.get(f"/calendar/events?date={TODAY.isoformat()}")
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert len(body["data"]) == 1


def test_update_event_success(client):
    event = make_event()
    updated = make_event(title="수정된 일정")
    with patch("app.services.calendar_service.CalendarRepository") as MockRepo:
        MockRepo.return_value.get_by_id.return_value = event
        MockRepo.return_value.update.return_value = updated
        res = client.patch("/calendar/events/1", json={"title": "수정된 일정"})
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert body["data"]["title"] == "수정된 일정"


def test_update_event_fail_when_not_found(client):
    with patch("app.services.calendar_service.CalendarRepository") as MockRepo:
        MockRepo.return_value.get_by_id.return_value = None
        res = client.patch("/calendar/events/999", json={"title": "없는 일정"})
    assert res.status_code == 404
    body = res.json()
    assert body["success"] is False
    assert body["error"]["code"] == "CALENDAR_EVENT_NOT_FOUND"


def test_update_event_fail_when_forbidden(client):
    event = make_event(user_id=999)
    with patch("app.services.calendar_service.CalendarRepository") as MockRepo:
        MockRepo.return_value.get_by_id.return_value = event
        res = client.patch("/calendar/events/1", json={"title": "남의 일정"})
    assert res.status_code == 403
    body = res.json()
    assert body["success"] is False
    assert body["error"]["code"] == "CALENDAR_FORBIDDEN"


def test_delete_event_success(client):
    event = make_event()
    with patch("app.services.calendar_service.CalendarRepository") as MockRepo:
        MockRepo.return_value.get_by_id.return_value = event
        res = client.delete("/calendar/events/1")
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True


def test_delete_event_fail_when_not_found(client):
    with patch("app.services.calendar_service.CalendarRepository") as MockRepo:
        MockRepo.return_value.get_by_id.return_value = None
        res = client.delete("/calendar/events/999")
    assert res.status_code == 404
    body = res.json()
    assert body["success"] is False
    assert body["error"]["code"] == "CALENDAR_EVENT_NOT_FOUND"


def test_update_one_sided_range_validated_against_existing(client):
    ev = make_event(start_at=NOW, end_at=NOW_PLUS_1H)
    with patch("app.services.calendar_service.CalendarRepository") as MockRepo:
        MockRepo.return_value.get_by_id.return_value = ev
        res = client.patch("/calendar/events/1", json={"start_at": (NOW_PLUS_1H + timedelta(hours=1)).isoformat()})
    assert res.status_code == 400


def test_create_mixed_naive_aware_no_500(client):
    res = client.post("/calendar/events", json={
        "title": "x", "start_at": "2026-07-10T10:00:00", "end_at": "2026-07-10T09:00:00+00:00"})
    assert res.status_code == 422


def test_create_empty_title_rejected(client):
    res = client.post("/calendar/events", json={
        "title": "", "start_at": "2026-07-10T10:00:00", "end_at": "2026-07-10T11:00:00"})
    assert res.status_code == 422
