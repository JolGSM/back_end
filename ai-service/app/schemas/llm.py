from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

CHAT_MAX_CHARS = 1000  # 챗봇 서버와 프론트 입력칸의 상한


class ChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=8000)

    @field_validator("content")
    @classmethod
    def truncate(cls, v: str) -> str:
        # 봇의 긴 답변이 history 로 돌아와도 챗봇 서버가 거절하지 않게 자른다
        return v[:CHAT_MAX_CHARS]


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=CHAT_MAX_CHARS)
    history: list[ChatTurn] = Field(default_factory=list, max_length=20)

    @field_validator("message")
    @classmethod
    def not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("message is blank")
        return v.strip()


class ChatResponse(BaseModel):
    answer: str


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
