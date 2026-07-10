from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Query
from jose import jwt, JWTError
from sqlalchemy.orm import Session
from typing import Dict, List, Tuple
from app.core.config import settings
from app.db.session import get_db
from app.repositories.room_repository import RoomRepository

router = APIRouter()

# user_id → list of WebSocket connections (global notification channel)
user_connections: Dict[int, List[WebSocket]] = {}


class ConnectionManager:
    def __init__(self):
        # room_id -> list of (WebSocket, user_id, nickname)
        self._rooms: Dict[int, List[Tuple[WebSocket, int, str]]] = {}

    def get_participant_count(self, room_id: int) -> int:
        return len(self._rooms.get(room_id, []))

    def get_participants(self, room_id: int) -> list[dict]:
        return [
            {"user_id": uid, "nickname": nick}
            for _, uid, nick in self._rooms.get(room_id, [])
        ]

    def is_empty(self, room_id: int) -> bool:
        return len(self._rooms.get(room_id, [])) == 0

    async def connect(self, room_id: int, websocket: WebSocket, user_id: int, nickname: str):
        await websocket.accept()
        if room_id not in self._rooms:
            self._rooms[room_id] = []
        self._rooms[room_id].append((websocket, user_id, nickname))
        if user_id not in user_connections:
            user_connections[user_id] = []
        user_connections[user_id].append(websocket)
        await self.broadcast(room_id, {
            "type": "room:user_joined",
            "room_id": room_id,
            "user_id": user_id,
            "nickname": nickname,
        })

    def disconnect(self, room_id: int, websocket: WebSocket) -> int | None:
        if room_id in self._rooms:
            for i, (ws, uid, _) in enumerate(self._rooms[room_id]):
                if ws is websocket:
                    self._rooms[room_id].pop(i)
                    if uid in user_connections:
                        user_connections[uid] = [w for w in user_connections[uid] if w is not websocket]
                        if not user_connections[uid]:
                            del user_connections[uid]
                    return uid
        return None

    async def broadcast(self, room_id: int, message: dict):
        for ws, _, _ in self._rooms.get(room_id, []):
            await ws.send_json(message)


manager = ConnectionManager()


@router.websocket("/rooms/{room_id}/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    room_id: int,
    token: str = Query(...),
    db: Session = Depends(get_db),
):
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=["HS256"])
        user_id = payload["user_id"]
        nickname = payload.get("nickname", f"user_{user_id}")
    except (JWTError, KeyError):
        await websocket.close(code=1008)
        return

    repo = RoomRepository(db)

    # SELECT FOR UPDATE: 동시 접속 시 9명 초과 차단
    room = repo.get_for_update(room_id)
    if not room or not room.is_active:
        await websocket.close(code=1008)
        return
    if room.participant_count >= 9:
        await websocket.close(code=4003)  # 4003: ROOM_FULL
        return
    repo.increment_participant_count(room)  # commit → 락 해제

    await manager.connect(room_id, websocket, user_id, nickname)
    try:
        while True:
            data = await websocket.receive_json()
            if data.get("type") == "chat:send":
                content = data.get("content")
                repo.save_message(room_id, user_id, content)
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
        repo.decrement_participant_count(room_id)
        await manager.broadcast(room_id, {
            "type": "room:user_left",
            "room_id": room_id,
            "user_id": user_id,
        })
        if manager.is_empty(room_id):
            room = repo.get_by_id(room_id)
            if room:
                repo.deactivate(room)
            await manager.broadcast(room_id, {
                "type": "room:deleted",
                "room_id": room_id,
            })
