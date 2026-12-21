import asyncio
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Query
from jose import jwt, JWTError
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool
from typing import Dict, List, Tuple
from app.core.config import settings
from app.db.session import get_db
from app.repositories.room_repository import RoomRepository

router = APIRouter()

# user_id → list of WebSocket connections (global notification channel)
user_connections: Dict[int, List[WebSocket]] = {}


GRACE_SECONDS = 20
MAX_PARTICIPANTS = 9
MAX_MESSAGE_LEN = 2000


class ConnectionManager:
    def __init__(self):
        # room_id -> list of (WebSocket, user_id, nickname)
        self._rooms: Dict[int, List[Tuple[WebSocket, int, str]]] = {}
        # room_id -> user_ids that passed the REST join check (비공개 방 WS/메시지 접근 허가)
        self._allowed: Dict[int, set] = {}

    def get_participant_count(self, room_id: int) -> int:
        return len(self._rooms.get(room_id, []))

    def get_participants(self, room_id: int) -> list[dict]:
        return [
            {"user_id": uid, "nickname": nick}
            for _, uid, nick in self._rooms.get(room_id, [])
        ]

    def is_empty(self, room_id: int) -> bool:
        return len(self._rooms.get(room_id, [])) == 0

    def allow(self, room_id: int, user_id: int) -> None:
        self._allowed.setdefault(room_id, set()).add(user_id)

    def can_access(self, room, user_id: int, has_invite: bool) -> bool:
        if not room.is_private:
            return True
        return room.owner_id == user_id or has_invite or user_id in self._allowed.get(room.room_id, ())

    def forget_room(self, room_id: int) -> None:
        self._allowed.pop(room_id, None)

    def register(self, room_id: int, websocket: WebSocket, user_id: int, nickname: str) -> bool:
        # await 없이 검사+등록을 끝내 동시 접속 시 정원 초과 레이스를 막는다
        conns = self._rooms.setdefault(room_id, [])
        if len(conns) >= MAX_PARTICIPANTS:
            if not conns:
                del self._rooms[room_id]
            return False
        conns.append((websocket, user_id, nickname))
        user_connections.setdefault(user_id, []).append(websocket)
        return True

    def disconnect(self, room_id: int, websocket: WebSocket) -> int | None:
        conns = self._rooms.get(room_id, [])
        for i, (ws, uid, _) in enumerate(conns):
            if ws is websocket:
                conns.pop(i)
                if not conns:
                    del self._rooms[room_id]
                if uid in user_connections:
                    user_connections[uid] = [w for w in user_connections[uid] if w is not websocket]
                    if not user_connections[uid]:
                        del user_connections[uid]
                return uid
        return None

    async def broadcast(self, room_id: int, message: dict):
        for ws, _, _ in list(self._rooms.get(room_id, [])):
            try:
                await ws.send_json(message)
            except Exception:
                pass  # 끊긴 소켓은 해당 핸들러가 정리한다


manager = ConnectionManager()


async def _reject(websocket: WebSocket, code: int) -> None:
    # 수락 전에 닫으면 브라우저는 HTTP 403 핸드셰이크 실패(코드 1006)만 보고 1008/4003 을 받지 못한다.
    await websocket.accept()
    await websocket.close(code=code)


@router.websocket("/rooms/{room_id}/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    room_id: int,
    token: str = Query(...),
    db: Session = Depends(get_db),
):
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=["HS256"], options={"require_exp": True})
        user_id = payload["user_id"]
        if not isinstance(user_id, int) or isinstance(user_id, bool) or payload.get("type") == "refresh":
            raise KeyError
        nickname = str(payload.get("nickname") or f"user_{user_id}")[:100]
    except (JWTError, KeyError):
        await _reject(websocket, 1008)
        return

    repo = RoomRepository(db)

    room = await run_in_threadpool(repo.get_by_id, room_id)
    if not room or not room.is_active:
        await _reject(websocket, 1008)
        return
    if room.is_private:
        has_invite = await run_in_threadpool(repo.has_valid_invite, room_id, user_id)
        if not manager.can_access(room, user_id, has_invite):
            await _reject(websocket, 1008)
            return
    # 소켓은 오래 열려 있으므로 조회가 끝난 DB 트랜잭션/연결을 풀에 즉시 돌려준다
    await run_in_threadpool(db.rollback)
    if not manager.register(room_id, websocket, user_id, nickname):
        await _reject(websocket, 4003)  # 4003: ROOM_FULL
        return

    try:
        await websocket.accept()
        await manager.broadcast(room_id, {
            "type": "room:user_joined",
            "room_id": room_id,
            "user_id": user_id,
            "nickname": nickname,
        })
        while True:
            data = await websocket.receive_json()
            if not isinstance(data, dict) or data.get("type") != "chat:send":
                continue
            content = data.get("content")
            if not isinstance(content, str) or not content.strip() or len(content) > MAX_MESSAGE_LEN:
                continue
            await run_in_threadpool(repo.save_message, room_id, user_id, content)
            await manager.broadcast(room_id, {
                "type": "chat:receive",
                "room_id": room_id,
                "user_id": user_id,
                "content": content,
            })
    except Exception:
        pass
    finally:
        manager.disconnect(room_id, websocket)
        await manager.broadcast(room_id, {
            "type": "room:user_left",
            "room_id": room_id,
            "user_id": user_id,
        })
        if manager.is_empty(room_id):
            await asyncio.sleep(GRACE_SECONDS)
            if manager.is_empty(room_id):
                room = await run_in_threadpool(repo.get_by_id, room_id)
                if room:
                    await run_in_threadpool(repo.deactivate, room)
                manager.forget_room(room_id)
                await manager.broadcast(room_id, {
                    "type": "room:deleted",
                    "room_id": room_id,
                })
