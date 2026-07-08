import re
import httpx
from datetime import date
from app.core.config import settings
from app.core.exceptions import SchoolMealNotFound, SchoolTimetableNotFound, SchoolNeisApiError

NEIS_BASE = "https://open.neis.go.kr/hub"
MEAL_TYPE_MAP = {"1": "breakfast", "2": "lunch", "3": "dinner"}


def _to_neis_date(d: date) -> str:
    return d.strftime("%Y%m%d")


def _clean_menu(item: str) -> str:
    return re.sub(r'\s*[\d.]+\s*$', '', item.strip()).strip()


def _common_params() -> dict:
    return {
        "KEY": settings.neis_api_key,
        "Type": "json",
        "ATPT_OFCDC_SC_CODE": settings.neis_atpt_ofcdc_sc_code,
        "SD_SCHUL_CODE": settings.neis_sd_schul_code,
    }


async def fetch_meals(target_date: date) -> list[dict]:
    params = {**_common_params(), "MLSV_YMD": _to_neis_date(target_date)}
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(f"{NEIS_BASE}/mealServiceDietInfo", params=params)
            response.raise_for_status()
            data = response.json()
    except (httpx.HTTPStatusError, httpx.TimeoutException, httpx.RequestError):
        raise SchoolNeisApiError()

    if "RESULT" in data:
        if data["RESULT"].get("CODE") == "INFO-200":
            raise SchoolMealNotFound()
        raise SchoolNeisApiError()

    try:
        rows = data["mealServiceDietInfo"][1]["row"]
    except (KeyError, IndexError):
        raise SchoolMealNotFound()

    meals = []
    for row in rows:
        meal_type = MEAL_TYPE_MAP.get(row.get("MMEAL_SC_CODE", ""), "unknown")
        raw_menu = row.get("DDISH_NM", "")
        menu = [_clean_menu(item) for item in raw_menu.split("<br/>") if item.strip()]
        meals.append({
            "meal_type": meal_type,
            "menu": menu,
            "calorie": row.get("CAL_INFO", ""),
        })
    return meals


async def fetch_timetable(target_date: date, grade: int, class_nm: int) -> list[dict]:
    sem = "1" if target_date.month <= 7 else "2"
    params = {
        **_common_params(),
        "AY": str(target_date.year),
        "SEM": sem,
        "ALL_TI_YMD": _to_neis_date(target_date),
        "GRADE": str(grade),
        "CLASS_NM": str(class_nm),
    }
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(f"{NEIS_BASE}/hisTimetable", params=params)
            response.raise_for_status()
            data = response.json()
    except (httpx.HTTPStatusError, httpx.TimeoutException, httpx.RequestError):
        raise SchoolNeisApiError()

    if "RESULT" in data:
        if data["RESULT"].get("CODE") == "INFO-200":
            raise SchoolTimetableNotFound()
        raise SchoolNeisApiError()

    try:
        rows = data["hisTimetable"][1]["row"]
    except (KeyError, IndexError):
        raise SchoolTimetableNotFound()

    periods = [
        {"period": int(row.get("PERIO", 0)), "subject": row.get("ITRT_CNTNT", "")}
        for row in rows
    ]
    return sorted(periods, key=lambda x: x["period"])
