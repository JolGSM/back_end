from datetime import datetime
from typing import Literal
from pydantic import BaseModel, model_validator


class CvEventCreate(BaseModel):
    event_type: Literal["drowsy", "distraction"]
    start_time: datetime
    end_time: datetime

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
