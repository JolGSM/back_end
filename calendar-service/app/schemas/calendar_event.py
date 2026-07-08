from datetime import datetime
from pydantic import BaseModel, model_validator

class EventCreate(BaseModel):
    title: str
    description: str | None = None
    start_at: datetime
    end_at: datetime

    @model_validator(mode="after")
    def validate_time_range(self):
        if self.start_at >= self.end_at:
            raise ValueError("end_at must be after start_at")
        return self

class EventUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    start_at: datetime | None = None
    end_at: datetime | None = None

    @model_validator(mode="after")
    def validate_time_range(self):
        if self.start_at and self.end_at and self.start_at >= self.end_at:
            raise ValueError("end_at must be after start_at")
        return self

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
