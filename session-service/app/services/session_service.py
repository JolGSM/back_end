import json
from datetime import datetime, timezone
from sqlalchemy.orm import Session as DBSession
from app.core.config import settings
from app.core.exceptions import (
    SessionAlreadyInProgress, SessionNotFound,
    SessionForbidden, SessionNotInProgress
)
from app.repositories.session_repository import SessionRepository
from app.schemas.session import SessionSummaryResponse

# 세션을 끝내지 않고 방치한 경우 누적 시간이 비정상적으로 커지는 것을 막는다.
MAX_SEGMENT_SECONDS = 12 * 3600


def _elapsed(now: datetime, since: datetime) -> int:
    return max(0, min(int((now - since).total_seconds()), MAX_SEGMENT_SECONDS))

class SessionService:
    def __init__(self, db: DBSession):
        self.repo = SessionRepository(db)

    def start_session(self, user_id: int) -> SessionSummaryResponse:
        if self.repo.get_in_progress(user_id) or self.repo.get_paused(user_id):
            raise SessionAlreadyInProgress()
        session = self.repo.create(user_id, datetime.now(timezone.utc))
        return SessionSummaryResponse.model_validate(session)

    def pause_session(self, user_id: int, session_id: int) -> SessionSummaryResponse:
        session = self._get_owned_session(user_id, session_id, for_update=True)
        if session.status != "in_progress":
            raise SessionNotInProgress()
        now = datetime.now(timezone.utc)
        elapsed = _elapsed(now, session.started_at)
        updated = self.repo.update(
            session,
            status="paused",
            paused_at=now,
            total_study_seconds=session.total_study_seconds + elapsed
        )
        return SessionSummaryResponse.model_validate(updated)

    def resume_session(self, user_id: int, session_id: int) -> SessionSummaryResponse:
        session = self._get_owned_session(user_id, session_id, for_update=True)
        if session.status != "paused":
            raise SessionNotInProgress()
        updated = self.repo.update(
            session,
            status="in_progress",
            started_at=datetime.now(timezone.utc),
            paused_at=None
        )
        return SessionSummaryResponse.model_validate(updated)

    def end_session(self, user_id: int, session_id: int) -> SessionSummaryResponse:
        session = self._get_owned_session(user_id, session_id, for_update=True)
        if session.status == "ended":
            raise SessionNotInProgress()
        now = datetime.now(timezone.utc)
        if session.status == "in_progress":
            total = session.total_study_seconds + _elapsed(now, session.started_at)
        else:
            total = session.total_study_seconds
        updated = self.repo.update(
            session,
            status="ended",
            ended_at=now,
            total_study_seconds=total
        )
        self._publish_session_ended(updated)
        return SessionSummaryResponse.model_validate(updated)

    def get_session(self, user_id: int, session_id: int) -> SessionSummaryResponse:
        session = self._get_owned_session(user_id, session_id)
        return SessionSummaryResponse.model_validate(session)

    def get_sessions(self, user_id: int) -> list[SessionSummaryResponse]:
        sessions = self.repo.get_by_user(user_id)
        return [SessionSummaryResponse.model_validate(s) for s in sessions]

    def _get_owned_session(self, user_id: int, session_id: int, for_update: bool = False):
        session = self.repo.get_by_id(session_id, for_update=for_update)
        if not session:
            raise SessionNotFound()
        if session.user_id != user_id:
            raise SessionForbidden()
        return session

    def _publish_session_ended(self, session) -> None:
        if not settings.rabbitmq_url:
            return
        try:
            import pika
            params = pika.URLParameters(settings.rabbitmq_url)
            params.socket_timeout = params.blocking_connection_timeout = 5
            connection = pika.BlockingConnection(params)
            try:
                channel = connection.channel()
                channel.queue_declare(queue="session.ended")
                channel.basic_publish(
                    exchange="",
                    routing_key="session.ended",
                    body=json.dumps({
                        "user_id": session.user_id,
                        "session_id": session.session_id,
                        "total_study_seconds": session.total_study_seconds,
                        "started_at": session.started_at.isoformat(),
                        "ended_at": session.ended_at.isoformat(),
                        "event_timestamp": datetime.now(timezone.utc).isoformat(),
                    })
                )
            finally:
                connection.close()
        except Exception:
            pass
