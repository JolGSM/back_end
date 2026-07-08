from datetime import date, datetime
from pydantic import BaseModel

class ExecutionRateResponse(BaseModel):
    user_id: int
    date: date
    execution_rate: float

class ActivityStatsResponse(BaseModel):
    user_id: int
    total_study_seconds: int
    session_count: int
    average_study_seconds: float

class PatternResponse(BaseModel):
    user_id: int
    pattern_summary: str

class StreakResponse(BaseModel):
    user_id: int
    current_streak: int
    longest_streak: int
    last_session_date: date | None

class BadgeResponse(BaseModel):
    badge_id: int
    name: str
    description: str
    achieved: bool
    achieved_at: datetime | None

class DailySummary(BaseModel):
    date: date
    study_seconds: int
    execution_rate: float

class WeeklyReportResponse(BaseModel):
    start_date: date
    end_date: date
    total_study_seconds: int
    session_count: int
    average_execution_rate: float
    current_streak: int
    drowsy_count: int
    distraction_count: int
    daily_summary: list[DailySummary]
