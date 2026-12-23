from datetime import datetime
from sqlalchemy import and_, or_
from sqlalchemy.orm import Session as DBSession
from app.models.session import Session

class SessionRepository:
    def __init__(self, db: DBSession):
        self.db = db

    def get_by_id(self, session_id: int, for_update: bool = False) -> Session | None:
        query = self.db.query(Session).filter(Session.session_id == session_id)
        # 동시 pause/end 요청이 같은 상태를 중복 처리하지 않도록 행 잠금
        return (query.with_for_update() if for_update else query).first()

    def get_in_progress(self, user_id: int) -> Session | None:
        return self.db.query(Session).filter(
            Session.user_id == user_id,
            Session.status == "in_progress"
        ).first()

    def get_paused(self, user_id: int) -> Session | None:
        return self.db.query(Session).filter(
            Session.user_id == user_id,
            Session.status == "paused"
        ).first()

    def get_stale(self, user_id: int, cutoff: datetime) -> list[Session]:
        """cutoff 이전부터 그대로인(진행 중이거나 일시정지 상태로 방치된) 세션."""
        return self.db.query(Session).filter(
            Session.user_id == user_id,
            or_(
                and_(Session.status == "in_progress", Session.started_at < cutoff),
                and_(Session.status == "paused", Session.paused_at < cutoff),
            ),
        ).all()

    def get_by_user(self, user_id: int) -> list[Session]:
        return self.db.query(Session).filter(Session.user_id == user_id).all()

    def create(self, user_id: int, started_at: datetime) -> Session:
        session = Session(user_id=user_id, started_at=started_at, status="in_progress")
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        return session

    def update(self, session: Session, **kwargs) -> Session:
        for key, value in kwargs.items():
            setattr(session, key, value)
        self.db.commit()
        self.db.refresh(session)
        return session
