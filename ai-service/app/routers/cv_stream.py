from __future__ import annotations

from typing import Dict, List

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from jose import JWTError, jwt

from app.clients import session_client
from app.core.config import settings
from app.core.exceptions import AiServiceUnavailable, CvForbidden, CvSessionNotFound

router = APIRouter()


class StreamManager:
    def __init__(self):
        self._subscribers: Dict[int, List[WebSocket]] = {}

    def subscribe(self, session_id: int, ws: WebSocket) -> None:
        self._subscribers.setdefault(session_id, []).append(ws)

    def unsubscribe(self, session_id: int, ws: WebSocket) -> None:
        subs = self._subscribers.get(session_id, [])
        if ws in subs:
            subs.remove(ws)
        if not subs:
            self._subscribers.pop(session_id, None)

    async def broadcast(self, session_id: int, data: dict) -> None:
        dead: List[WebSocket] = []
        for ws in list(self._subscribers.get(session_id, [])):
            try:
                await ws.send_json(data)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.unsubscribe(session_id, ws)


stream_manager = StreamManager()


def _decode_token(token: str) -> int | None:
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=["HS256"])
        user_id = payload.get("user_id")
        if not isinstance(user_id, int) or payload.get("type") == "refresh":
            return None
        return user_id
    except JWTError:
        return None


async def _reject(ws: WebSocket, code: int = 4001) -> None:
    await ws.accept()
    await ws.close(code=code)


def _token_from_header(ws: WebSocket) -> str:
    auth = ws.headers.get("authorization", "")
    if auth.startswith("Bearer "):
        return auth[7:]
    return ""


async def _authorize(ws: WebSocket, session_id: int, token: str) -> bool:
    """토큰이 유효하고 그 사용자의 세션일 때만 허용한다 (세션 번호만 바꿔서 남의 스트림을 보거나 주입하는 것을 막는다)."""
    if _decode_token(token) is None:
        await _reject(ws)
        return False
    try:
        await session_client.get_session(session_id, token)
    except (CvForbidden, CvSessionNotFound):
        await _reject(ws, 4003)
        return False
    except AiServiceUnavailable:
        await _reject(ws, 1011)
        return False
    return True


@router.websocket("/ws/cv/sessions/{session_id}/stream/ingest")
async def cv_ingest(ws: WebSocket, session_id: int):
    if not await _authorize(ws, session_id, _token_from_header(ws)):
        return
    await ws.accept()
    try:
        while True:
            data = await ws.receive_json()
            await stream_manager.broadcast(session_id, data)
    except WebSocketDisconnect:
        pass


@router.websocket("/ws/cv/sessions/{session_id}/stream")
async def cv_stream(ws: WebSocket, session_id: int, token: str = ""):
    if not await _authorize(ws, session_id, token):
        return
    await ws.accept()
    stream_manager.subscribe(session_id, ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        stream_manager.unsubscribe(session_id, ws)
