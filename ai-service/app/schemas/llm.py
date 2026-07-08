from datetime import date, datetime
from pydantic import BaseModel


class ScheduleFeedbackRequest(BaseModel):
    date: date


class DailyFeedbackRequest(BaseModel):
    date: date


class ScheduleFeedbackContent(BaseModel):
    summary: str
    suggestions: list[str]


class SessionFeedbackContent(BaseModel):
    summary: str
    analysis: str
    advice: str


class DailyFeedbackContent(BaseModel):
    execution_summary: str
    pattern_analysis: str
    tomorrow_suggestion: str


class FeedbackResponse(BaseModel):
    feedback_id: int
    status: str
    content: dict

    class Config:
        from_attributes = True


class FeedbackListResponse(BaseModel):
    feedbacks: list[dict]
    page: int
    size: int
    total: int
