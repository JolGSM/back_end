import json
import httpx
from datetime import date
from app.core.config import settings
from app.core.exceptions import SchoolMealNotFound, SchoolTimetableNotFound, SchoolNeisApiError

DATAGSM_BASE = "https://openapi.datagsm.kr"

MEAL_TYPE_MAP = {
    "BREAKFAST": "breakfast", "조식": "breakfast",
    "LUNCH": "lunch", "중식": "lunch",
    "DINNER": "dinner", "석식": "dinner",
}


def _headers() -> dict:
    return {"X-API-KEY": settings.datagsm_api_key}


def _items(data, key: str) -> list[dict]:
    # 업스트림 응답 형태가 어긋나면 500 대신 502 로 처리한다
    try:
        items = (data.get("data") or {}).get(key) or []
        if not isinstance(items, list) or not all(isinstance(i, dict) for i in items):
            raise TypeError
        return items
    except (AttributeError, TypeError):
        raise SchoolNeisApiError()


async def fetch_meals(target_date: date) -> list[dict]:
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(10.0, connect=5.0)) as client:
            response = await client.get(
                f"{DATAGSM_BASE}/v1/neis/meals",
                headers=_headers(),
                params={"date": target_date.isoformat()},
            )
            if response.status_code == 404:
                raise SchoolMealNotFound()
            response.raise_for_status()
            data = response.json()
    except SchoolMealNotFound:
        raise
    except (httpx.HTTPStatusError, httpx.TimeoutException, httpx.RequestError, json.JSONDecodeError):
        raise SchoolNeisApiError()

    meals_raw = _items(data, "meals")
    if not meals_raw:
        raise SchoolMealNotFound()

    meals = []
    for m in meals_raw:
        raw_type = str(m.get("mealType", m.get("meal_type", "")) or "")
        meal_type = MEAL_TYPE_MAP.get(raw_type.upper(), raw_type.lower())

        menu_raw = m.get("menu", [])
        if isinstance(menu_raw, str):
            menu = [item.strip() for item in menu_raw.split("<br/>") if item.strip()]
        else:
            menu = [str(item) for item in menu_raw]

        meals.append({
            "meal_type": meal_type,
            "menu": menu,
            "calorie": str(m.get("calorie", m.get("kcal", "")) or ""),
        })
    return meals


async def fetch_timetable(target_date: date, grade: int, class_nm: int) -> list[dict]:
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(10.0, connect=5.0)) as client:
            response = await client.get(
                f"{DATAGSM_BASE}/v1/neis/timetables",
                headers=_headers(),
                params={"date": target_date.isoformat(), "grade": grade, "classNum": class_nm},
            )
            if response.status_code == 404:
                raise SchoolTimetableNotFound()
            response.raise_for_status()
            data = response.json()
    except SchoolTimetableNotFound:
        raise
    except (httpx.HTTPStatusError, httpx.TimeoutException, httpx.RequestError, json.JSONDecodeError):
        raise SchoolNeisApiError()

    timetables_raw = _items(data, "timetables")
    if not timetables_raw:
        raise SchoolTimetableNotFound()

    periods = [
        {"period": t["period"], "subject": str(t.get("subject", t.get("itrtCntnt", "")) or "")}
        for t in timetables_raw
        if isinstance(t.get("period"), int)
    ]
    return sorted(periods, key=lambda x: x["period"])
