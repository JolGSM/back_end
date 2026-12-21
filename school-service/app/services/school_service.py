import asyncio
from datetime import date, timedelta
from app.clients import neis_client
from app.cache import get_cache, set_cache
from app.core.exceptions import SchoolTimetableNotFound, SchoolNeisApiError
from app.schemas.school import (
    MealResponse, MealItem,
    TimetableResponse, PeriodItem,
    WeekTimetableResponse, WeekDayTimetable,
)

WEEKDAY_NAMES = ["MON", "TUE", "WED", "THU", "FRI"]


class SchoolService:
    async def get_meals(self, target_date: date) -> MealResponse:
        cache_key = f"meals:{target_date}"
        cached = get_cache(cache_key)
        if cached:
            return cached

        meals_data = await neis_client.fetch_meals(target_date)
        result = MealResponse(
            date=str(target_date),
            meals=[MealItem(**m) for m in meals_data],
        )
        set_cache(cache_key, result)
        return result

    async def get_timetable(self, target_date: date, grade: int, class_nm: int) -> TimetableResponse:
        cache_key = f"timetable:{target_date}:{grade}:{class_nm}"
        cached = get_cache(cache_key)
        if cached:
            return cached

        periods_data = await neis_client.fetch_timetable(target_date, grade, class_nm)
        result = TimetableResponse(
            date=str(target_date),
            grade=grade,
            class_nm=class_nm,
            periods=[PeriodItem(**p) for p in periods_data],
        )
        set_cache(cache_key, result)
        return result

    async def get_week_timetable(self, start_date: date, grade: int, class_nm: int) -> WeekTimetableResponse:
        cache_key = f"week_timetable:{start_date}:{grade}:{class_nm}"
        cached = get_cache(cache_key)
        if cached:
            return cached

        end_date = start_date + timedelta(days=4)
        dates = [start_date + timedelta(days=i) for i in range(len(WEEKDAY_NAMES))]
        results = await asyncio.gather(
            *(neis_client.fetch_timetable(d, grade, class_nm) for d in dates),
            return_exceptions=True,
        )
        days = []
        neis_failed = False
        for current_date, weekday, r in zip(dates, WEEKDAY_NAMES, results):
            if isinstance(r, SchoolNeisApiError):
                neis_failed = True
            elif isinstance(r, Exception) and not isinstance(r, SchoolTimetableNotFound):
                raise r
            periods = [] if isinstance(r, Exception) else [PeriodItem(**p) for p in r]
            days.append(WeekDayTimetable(
                date=str(current_date),
                weekday=weekday,
                periods=periods,
            ))

        result = WeekTimetableResponse(
            start_date=str(start_date),
            end_date=str(end_date),
            grade=grade,
            class_nm=class_nm,
            days=days,
        )
        if not neis_failed:  # 일시적 업스트림 오류가 섞인 결과는 캐시하지 않는다
            set_cache(cache_key, result)
        return result
