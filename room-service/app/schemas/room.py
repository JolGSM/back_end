from datetime import datetime
from pydantic import BaseModel


class RoomCreate(BaseModel):
    name: str
    is_private: bool = False
    password: str | None = None


class ParticipantPreview(BaseModel):
    user_id: int
    nickname: str


class RoomResponse(BaseModel):
    room_id: int
    owner_id: int
    name: str
    is_private: bool
    is_active: bool
    participant_count: int
    created_at: datetime

    class Config:
        from_attributes = True


class RoomListItemResponse(BaseModel):
    room_id: int
    owner_id: int
    name: str
    is_private: bool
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
    room_url: str


class JoinRequest(BaseModel):
    password: str | None = None


class InviteCreate(BaseModel):
    friend_user_id: int


class InviteResponse(BaseModel):
    invite_id: int
    room_id: int
    inviter_id: int
    invitee_id: int
    status: str
    expires_at: datetime

    class Config:
        from_attributes = True


class ReceivedInviteResponse(BaseModel):
    invite_id: int
    room_id: int
    room_name: str
    inviter_id: int
    inviter_nickname: str
    status: str
    expires_at: datetime

    class Config:
        from_attributes = True
