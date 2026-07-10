from datetime import datetime, date, timezone
from sqlalchemy import String, DateTime, Date, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base


class LlmFeedback(Base):
    __tablename__ = "llm_feedbacks"

    feedback_id: Mapped[int] = mapped_column(primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    feedback_type: Mapped[str] = mapped_column(String(20), nullable=False)  # schedule | session | daily
    ref_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    ref_session_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="completed")
    content: Mapped[str] = mapped_column(Text, nullable=False)  # JSON
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
