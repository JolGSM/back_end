from datetime import datetime
from pydantic import BaseModel, Field, field_validator


def _check_password_bytes(value: str | None) -> str | None:
    # bcrypt는 72바이트까지만 보므로 한글 같은 다바이트 문자는 글자 수가 아니라 바이트로 센다
    # (넘기면 앞부분만 비교되어 일부만 맞아도 입장되는 문제가 생긴다)
    if value is not None and len(value.encode("utf-8")) > 72:
        raise ValueError("비밀번호는 72바이트(영문·숫자 72자, 한글 24자) 이하여야 합니다")
    return value


class RoomCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    is_private: bool = False
    password: str | None = Field(default=None, max_length=72)  # bcrypt 입력 한도

    _password_bytes = field_validator("password")(_check_password_bytes)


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
    livekit_url: str


class JoinRequest(BaseModel):
    password: str | None = Field(default=None, max_length=72)

    _password_bytes = field_validator("password")(_check_password_bytes)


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
