from datetime import datetime, timezone
from sqlalchemy import String, DateTime, Integer, Computed, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base

class Session(Base):
    __tablename__ = "sessions"
    __table_args__ = (
        UniqueConstraint('_active_lock', name='uq_one_active_session'),
    )

    session_id: Mapped[int] = mapped_column(primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="in_progress")
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    paused_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    total_study_seconds: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    _active_lock: Mapped[int | None] = mapped_column(
        Integer,
        Computed("IF(status IN ('in_progress', 'paused'), user_id, NULL)", persisted=False),
        nullable=True,
    )
