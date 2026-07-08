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
        days = []
        for i, weekday in enumerate(WEEKDAY_NAMES):
            current_date = start_date + timedelta(days=i)
            try:
                periods_data = await neis_client.fetch_timetable(current_date, grade, class_nm)
                periods = [PeriodItem(**p) for p in periods_data]
            except (SchoolTimetableNotFound, SchoolNeisApiError):
                periods = []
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
        set_cache(cache_key, result)
        return result
