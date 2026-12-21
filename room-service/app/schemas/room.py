from datetime import datetime
from pydantic import BaseModel, Field


class RoomCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    is_private: bool = False
    password: str | None = Field(default=None, max_length=72)  # bcrypt 입력 한도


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
    room_url: str | None = None  # 프론트가 방 이름으로 URL 을 추측하지 않도록 내려준다


class JoinRequest(BaseModel):
    password: str | None = Field(default=None, max_length=72)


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
