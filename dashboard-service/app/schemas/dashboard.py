from datetime import date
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
