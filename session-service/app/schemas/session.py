from datetime import datetime
from pydantic import BaseModel

class SessionCreate(BaseModel):
    pass

class SessionSummaryResponse(BaseModel):
    session_id: int
    user_id: int
    status: str
    started_at: datetime
    paused_at: datetime | None
    ended_at: datetime | None
    total_study_seconds: int
    created_at: datetime

    class Config:
        from_attributes = True
