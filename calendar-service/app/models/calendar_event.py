from datetime import datetime, timezone
from sqlalchemy import String, DateTime, Text, Integer, Boolean
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base

class CalendarEvent(Base):
    __tablename__ = "calendar_events"

    event_id: Mapped[int] = mapped_column(primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    goal_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)  # 사용자가 정한 목표 시간(분)
    priority: Mapped[str] = mapped_column(String(10), nullable=False, default="보통", server_default="보통")
    completed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc)
    )
