from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Query
from jose import jwt, JWTError
from sqlalchemy.orm import Session
from typing import Dict, List
from app.core.config import settings
from app.db.session import get_db
from app.repositories.room_repository import RoomRepository

router = APIRouter()

class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[int, List[WebSocket]] = {}

    async def connect(self, room_id: int, websocket: WebSocket):
        await websocket.accept()
        if room_id not in self.active_connections:
            self.active_connections[room_id] = []
        self.active_connections[room_id].append(websocket)

    def disconnect(self, room_id: int, websocket: WebSocket):
        if room_id in self.active_connections:
            connections = self.active_connections[room_id]
            if websocket in connections:
                connections.remove(websocket)

    async def broadcast(self, room_id: int, message: dict):
        for connection in self.active_connections.get(room_id, []):
            await connection.send_json(message)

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
    except JWTError:
        await websocket.close(code=1008)
        return

    await manager.connect(room_id, websocket)
    repo = RoomRepository(db)
    try:
        while True:
            data = await websocket.receive_json()
            event_type = data.get("type")
            if event_type == "chat:send":
                content = data.get("content")
                repo.save_message(room_id, user_id, content)
                await manager.broadcast(room_id, {
                    "type": "chat:receive",
                    "room_id": room_id,
                    "user_id": user_id,
                    "content": content,
                })
    except WebSocketDisconnect:
        manager.disconnect(room_id, websocket)
        await manager.broadcast(room_id, {
            "type": "room:user_left",
            "room_id": room_id,
        })
