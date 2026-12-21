from datetime import datetime, timezone
from sqlalchemy import String, DateTime, Integer, Boolean, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base

class BlockRule(Base):
    __tablename__ = "block_rules"
    __table_args__ = (
        # 같은 사용자가 같은 도메인을 중복 등록하지 못하게 막는다
        UniqueConstraint("user_id", "url_pattern", name="uq_block_rules_user_pattern"),
    )

    rule_id: Mapped[int] = mapped_column(primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    url_pattern: Mapped[str] = mapped_column(String(253), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
