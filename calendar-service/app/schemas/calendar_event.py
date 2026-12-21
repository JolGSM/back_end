from datetime import datetime, timezone
from pydantic import BaseModel, Field, model_validator


def to_utc(dt: datetime) -> datetime:
    # naive 와 aware 비교 시 TypeError(500) 방지: naive 는 UTC 로 간주
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


class EventCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    start_at: datetime
    end_at: datetime

    @model_validator(mode="after")
    def validate_time_range(self):
        if to_utc(self.start_at) >= to_utc(self.end_at):
            raise ValueError("end_at must be after start_at")
        return self

class EventUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    start_at: datetime | None = None
    end_at: datetime | None = None

    @model_validator(mode="after")
    def validate_time_range(self):
        if self.start_at and self.end_at and to_utc(self.start_at) >= to_utc(self.end_at):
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
