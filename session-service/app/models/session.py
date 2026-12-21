from datetime import datetime, timezone
from sqlalchemy import String, DateTime, Integer, Computed, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import TypeDecorator
from app.db.base import Base

class UTCDateTime(TypeDecorator):
    """MySQL DATETIME 은 tz 를 버리므로 읽을 때 UTC 로 복원한다 (naive/aware 연산 TypeError 방지)."""
    impl = DateTime
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is not None and value.tzinfo is not None:
            value = value.astimezone(timezone.utc).replace(tzinfo=None)
        return value

    def process_result_value(self, value, dialect):
        return value.replace(tzinfo=timezone.utc) if value is not None else None


class Session(Base):
    __tablename__ = "sessions"
    __table_args__ = (
        UniqueConstraint('_active_lock', name='uq_one_active_session'),
    )

    session_id: Mapped[int] = mapped_column(primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="in_progress")
    started_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    paused_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    total_study_seconds: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(
        UTCDateTime(), default=lambda: datetime.now(timezone.utc)
    )
    _active_lock: Mapped[int | None] = mapped_column(
        Integer,
        Computed("IF(status IN ('in_progress', 'paused'), user_id, NULL)", persisted=False),
        nullable=True,
    )
