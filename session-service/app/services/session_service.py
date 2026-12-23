import json
from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session as DBSession
from app.core.config import settings
from app.core.exceptions import (
    SessionAlreadyInProgress, SessionNotFound,
    SessionForbidden, SessionNotInProgress
)
from app.repositories.session_repository import SessionRepository
from app.schemas.session import SessionSummaryResponse

# 한 구간(시작/재개 ~ 정지/종료)이 이보다 길면 끝내지 않고 방치한 것으로 본다.
# 방치 구간은 공부 시간으로 치지 않고, 세션은 다음 조회·시작 때 자동으로 종료한다.
MAX_SEGMENT_SECONDS = 12 * 3600


def _elapsed(now: datetime, since: datetime) -> int:
    seconds = int((now - since).total_seconds())
    return 0 if seconds > MAX_SEGMENT_SECONDS else max(0, seconds)

class SessionService:
    def __init__(self, db: DBSession):
        self.repo = SessionRepository(db)

    def _expire_stale(self, user_id: int) -> None:
        """방치된 세션(구간이 12시간 넘게 이어진 진행 중·일시정지 세션)을 마지막 활동 시각에 맞춰 자동 종료한다."""
        cutoff = datetime.now(timezone.utc) - timedelta(seconds=MAX_SEGMENT_SECONDS)
        for stale in self.repo.get_stale(user_id, cutoff):
            since = stale.started_at if stale.status == "in_progress" else stale.paused_at
            self._publish_session_ended(self.repo.update(stale, status="ended", ended_at=since))

    def start_session(self, user_id: int) -> SessionSummaryResponse:
        self._expire_stale(user_id)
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
        self._expire_stale(user_id)
        session = self._get_owned_session(user_id, session_id)
        return SessionSummaryResponse.model_validate(session)

    def get_sessions(self, user_id: int) -> list[SessionSummaryResponse]:
        self._expire_stale(user_id)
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
