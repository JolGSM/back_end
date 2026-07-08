from datetime import datetime
from pydantic import BaseModel

class RoomCreate(BaseModel):
    name: str

class RoomResponse(BaseModel):
    room_id: int
    owner_id: int
    name: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True

class MessageResponse(BaseModel):
    message_id: int
    room_id: int
    user_id: int
    content: str
    sent_at: datetime

    class Config:
        from_attributes = True

class JoinResponse(BaseModel):
    join_token: str
