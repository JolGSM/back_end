from pydantic import BaseModel


class MealItem(BaseModel):
    meal_type: str
    menu: list[str]
    calorie: str


class MealResponse(BaseModel):
    date: str
    meals: list[MealItem]


class PeriodItem(BaseModel):
    period: int
    subject: str


class TimetableResponse(BaseModel):
    date: str
    grade: int
    class_nm: int
    periods: list[PeriodItem]


class WeekDayTimetable(BaseModel):
    date: str
    weekday: str
    periods: list[PeriodItem]


class WeekTimetableResponse(BaseModel):
    start_date: str
    end_date: str
    grade: int
    class_nm: int
    days: list[WeekDayTimetable]
