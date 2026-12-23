from datetime import datetime, timedelta, timezone
from typing import Literal
from pydantic import BaseModel, Field, model_validator


def to_utc(dt: datetime) -> datetime:
    # naive 와 aware 비교 시 TypeError(500) 방지: naive 는 UTC 로 간주
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


KST = timezone(timedelta(hours=9))


def to_kst_naive(dt: datetime | None) -> datetime | None:
    # 프론트는 offset 없는 KST 시계 시각("2026-03-10T18:00:00")을 주고받고 날짜 필터도 그 값 기준이다.
    # offset 이 있는 입력은 같은 규칙(KST 시계 시각)으로 맞춰 저장한다.
    return dt.astimezone(KST).replace(tzinfo=None) if dt is not None and dt.tzinfo else dt


Priority = Literal["높음", "보통", "낮음"]


class EventCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    start_at: datetime
    end_at: datetime
    goal_minutes: int | None = Field(default=None, ge=1, le=24 * 60)
    priority: Priority = "보통"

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
    goal_minutes: int | None = Field(default=None, ge=1, le=24 * 60)
    priority: Priority | None = None
    completed: bool | None = None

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
    goal_minutes: int | None = None
    priority: str = "보통"
    completed: bool = False
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
