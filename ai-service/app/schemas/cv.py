from datetime import datetime, timezone
from typing import Literal
from pydantic import BaseModel, field_validator, model_validator


class CvEventCreate(BaseModel):
    event_type: Literal["drowsy", "distraction"]
    start_time: datetime
    end_time: datetime

    @field_validator("start_time", "end_time")
    @classmethod
    def assume_utc(cls, value: datetime) -> datetime:
        # 타임존이 없는 시각은 UTC 로 간주한다. 한쪽만 있으면 비교·시간 계산에서 TypeError(500)가 난다.
        return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value

    @model_validator(mode="after")
    def validate_time_range(self):
        if self.start_time >= self.end_time:
            raise ValueError("end_time must be after start_time")
        return self


class CvEventResponse(BaseModel):
    id: int
    event_type: str
    duration_seconds: int

    class Config:
        from_attributes = True


class CvSummaryResponse(BaseModel):
    drowsy_count: int
    total_drowsy_seconds: int
    distraction_count: int
    total_distraction_seconds: int
