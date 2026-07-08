from datetime import datetime, timezone, timedelta
from sqlalchemy import String, DateTime, Integer
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base


class RoomInvite(Base):
    __tablename__ = "room_invites"

    invite_id: Mapped[int] = mapped_column(primary_key=True, index=True)
    room_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    inviter_id: Mapped[int] = mapped_column(Integer, nullable=False)
    invitee_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    inviter_nickname: Mapped[str] = mapped_column(String(100), nullable=False)
    room_name: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="pending")
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc) + timedelta(hours=1),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
