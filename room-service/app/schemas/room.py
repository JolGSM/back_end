from datetime import datetime
from pydantic import BaseModel

class RoomCreate(BaseModel):
    name: str

class ParticipantPreview(BaseModel):
    user_id: int
    nickname: str

class RoomResponse(BaseModel):
    room_id: int
    owner_id: int
    name: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True

class RoomListItemResponse(BaseModel):
    room_id: int
    owner_id: int
    name: str
    is_active: bool
    participant_count: int
    participants_preview: list[ParticipantPreview]
    created_at: datetime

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
