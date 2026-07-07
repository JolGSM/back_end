import os

os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key")
os.environ.setdefault("DATABASE_URL", "postgresql://placeholder:placeholder@localhost/test")
os.environ.setdefault("AI_SERVICE_URL", "http://ai-service:8010")

from unittest.mock import patch, MagicMock
import pytest
from datetime import datetime, timezone, date
from fastapi.testclient import TestClient

from app.main import app
from app.core.security import get_current_user
from app.db.session import get_db
from app.models.calendar_event import CalendarEvent

NOW = datetime.now(timezone.utc)
TODAY = date.today()


def make_event(**kwargs):
    defaults = {
        "event_id": 1,
        "user_id": 1,
        "title": "테스트 일정",
        "description": None,
        "start_at": NOW,
        "end_at": NOW,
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
            "end_at": NOW.isoformat(),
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
    assert res.status_code == 403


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
