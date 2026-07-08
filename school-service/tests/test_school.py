import os

os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key")
os.environ.setdefault("NEIS_API_KEY", "test-neis-key")
os.environ.setdefault("NEIS_ATPT_OFCDC_SC_CODE", "J10")
os.environ.setdefault("NEIS_SD_SCHUL_CODE", "7430310")

from unittest.mock import patch, AsyncMock
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.core.security import get_current_user

app.dependency_overrides[get_current_user] = lambda: 1

MOCK_MEALS = [
    {"meal_type": "lunch", "menu": ["잡곡밥", "된장찌개", "치킨까스"], "calorie": "850.2 Kcal"}
]
MOCK_PERIODS = [
    {"period": 1, "subject": "수학"},
    {"period": 2, "subject": "영어"},
]


@pytest.fixture(autouse=True)
def clear_cache():
    from app import cache
    cache._cache.clear()
    yield
    cache._cache.clear()


@pytest.fixture
def client():
    return TestClient(app)


def test_get_meals_success(client):
    with patch("app.services.school_service.neis_client.fetch_meals", new_callable=AsyncMock) as mock:
        mock.return_value = MOCK_MEALS
        res = client.get("/school/meals?date=2026-07-08")
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert body["data"]["date"] == "2026-07-08"
    assert len(body["data"]["meals"]) == 1
    assert body["data"]["meals"][0]["meal_type"] == "lunch"
    assert body["data"]["meals"][0]["menu"] == ["잡곡밥", "된장찌개", "치킨까스"]


def test_get_meals_default_date(client):
    with patch("app.services.school_service.neis_client.fetch_meals", new_callable=AsyncMock) as mock:
        mock.return_value = MOCK_MEALS
        res = client.get("/school/meals")
    assert res.status_code == 200
    assert res.json()["success"] is True


def test_get_meals_not_found(client):
    from app.core.exceptions import SchoolMealNotFound
    with patch("app.services.school_service.neis_client.fetch_meals", new_callable=AsyncMock) as mock:
        mock.side_effect = SchoolMealNotFound()
        res = client.get("/school/meals?date=2026-07-05")
    assert res.status_code == 404
    assert res.json()["error"]["code"] == "SCHOOL_MEAL_NOT_FOUND"


def test_get_meals_neis_error(client):
    from app.core.exceptions import SchoolNeisApiError
    with patch("app.services.school_service.neis_client.fetch_meals", new_callable=AsyncMock) as mock:
        mock.side_effect = SchoolNeisApiError()
        res = client.get("/school/meals?date=2026-07-08")
    assert res.status_code == 502
    assert res.json()["error"]["code"] == "SCHOOL_NEIS_API_ERROR"


def test_get_timetable_success(client):
    with patch("app.services.school_service.neis_client.fetch_timetable", new_callable=AsyncMock) as mock:
        mock.return_value = MOCK_PERIODS
        res = client.get("/school/timetable?date=2026-07-08&grade=2&class_nm=3")
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert body["data"]["grade"] == 2
    assert body["data"]["class_nm"] == 3
    assert len(body["data"]["periods"]) == 2
    assert body["data"]["periods"][0]["subject"] == "수학"


def test_get_timetable_not_found(client):
    from app.core.exceptions import SchoolTimetableNotFound
    with patch("app.services.school_service.neis_client.fetch_timetable", new_callable=AsyncMock) as mock:
        mock.side_effect = SchoolTimetableNotFound()
        res = client.get("/school/timetable?date=2026-07-05&grade=2&class_nm=3")
    assert res.status_code == 404
    assert res.json()["error"]["code"] == "SCHOOL_TIMETABLE_NOT_FOUND"


def test_get_week_timetable_success(client):
    with patch("app.services.school_service.neis_client.fetch_timetable", new_callable=AsyncMock) as mock:
        mock.return_value = MOCK_PERIODS
        res = client.get("/school/timetable/week?start_date=2026-07-06&grade=2&class_nm=3")
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert body["data"]["start_date"] == "2026-07-06"
    assert body["data"]["end_date"] == "2026-07-10"
    assert len(body["data"]["days"]) == 5
    assert body["data"]["days"][0]["weekday"] == "MON"
    assert body["data"]["days"][4]["weekday"] == "FRI"


def test_get_week_timetable_partial_failure(client):
    from app.core.exceptions import SchoolTimetableNotFound
    call_count = 0

    async def mock_fetch(target_date, grade, class_nm):
        nonlocal call_count
        call_count += 1
        if call_count == 3:
            raise SchoolTimetableNotFound()
        return MOCK_PERIODS

    with patch("app.services.school_service.neis_client.fetch_timetable", side_effect=mock_fetch):
        res = client.get("/school/timetable/week?start_date=2026-07-06&grade=2&class_nm=3")
    assert res.status_code == 200
    body = res.json()
    assert len(body["data"]["days"]) == 5
    assert body["data"]["days"][2]["periods"] == []
