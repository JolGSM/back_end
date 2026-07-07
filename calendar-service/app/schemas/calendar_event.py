from datetime import datetime
from pydantic import BaseModel

class EventCreate(BaseModel):
    title: str
    description: str | None = None
    start_at: datetime
    end_at: datetime

class EventUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    start_at: datetime | None = None
    end_at: datetime | None = None

class EventResponse(BaseModel):
    event_id: int
    user_id: int
    title: str
    description: str | None
    start_at: datetime
    end_at: datetime
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
