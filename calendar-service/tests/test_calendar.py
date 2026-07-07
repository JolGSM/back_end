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
