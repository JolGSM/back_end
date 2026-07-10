import json
from datetime import date
from sqlalchemy.orm import Session
from app.models.llm_feedback import LlmFeedback


class LlmRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, user_id: int, feedback_type: str, content: dict,
               ref_date: date | None = None, ref_session_id: int | None = None) -> LlmFeedback:
        fb = LlmFeedback(
            user_id=user_id,
            feedback_type=feedback_type,
            ref_date=ref_date,
            ref_session_id=ref_session_id,
            status="completed",
            content=json.dumps(content, ensure_ascii=False),
        )
        self.db.add(fb)
        self.db.commit()
        self.db.refresh(fb)
        return fb

    def get_by_session(self, user_id: int, session_id: int) -> LlmFeedback | None:
        return (
            self.db.query(LlmFeedback)
            .filter(LlmFeedback.user_id == user_id, LlmFeedback.ref_session_id == session_id)
            .first()
        )

    def get_by_user_paginated(self, user_id: int, feedback_type: str | None,
                               page: int, size: int) -> tuple[list[LlmFeedback], int]:
        q = self.db.query(LlmFeedback).filter(LlmFeedback.user_id == user_id)
        if feedback_type:
            q = q.filter(LlmFeedback.feedback_type == feedback_type)
        total = q.count()
        items = q.order_by(LlmFeedback.created_at.desc()).offset((page - 1) * size).limit(size).all()
        return items, total
