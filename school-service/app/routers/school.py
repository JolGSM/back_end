from datetime import date as date_cls, timedelta
from fastapi import APIRouter, Depends, Query
from app.core.security import get_current_user
from app.schemas.common import SuccessResponse
from app.schemas.school import MealResponse, TimetableResponse, WeekTimetableResponse
from app.services.school_service import SchoolService

router = APIRouter(prefix="/school", tags=["School"])


@router.get("/meals", response_model=SuccessResponse[MealResponse])
async def get_meals(
    date: date_cls | None = Query(default=None),
    user_id: int = Depends(get_current_user),
):
    if date is None:
        date = date_cls.today()
    service = SchoolService()
    result = await service.get_meals(date)
    return SuccessResponse(data=result)


@router.get("/timetable/week", response_model=SuccessResponse[WeekTimetableResponse])
async def get_week_timetable(
    start_date: date_cls | None = Query(default=None),
    grade: int = Query(..., ge=1, le=3),
    class_nm: int = Query(..., ge=1, le=20),
    user_id: int = Depends(get_current_user),
):
    if start_date is None:
        today = date_cls.today()
        start_date = today - timedelta(days=today.weekday())
    service = SchoolService()
    result = await service.get_week_timetable(start_date, grade, class_nm)
    return SuccessResponse(data=result)


@router.get("/timetable", response_model=SuccessResponse[TimetableResponse])
async def get_timetable(
    date: date_cls | None = Query(default=None),
    grade: int = Query(..., ge=1, le=3),
    class_nm: int = Query(..., ge=1, le=20),
    user_id: int = Depends(get_current_user),
):
    if date is None:
        date = date_cls.today()
    service = SchoolService()
    result = await service.get_timetable(date, grade, class_nm)
    return SuccessResponse(data=result)
