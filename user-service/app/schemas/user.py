from datetime import datetime
from pydantic import BaseModel, Field, field_validator


class ProfileResponse(BaseModel):
    user_id: int
    nickname: str
    profile_image_url: str | None
    status_message: str | None

    class Config:
        from_attributes = True


class OtherProfileResponse(BaseModel):
    user_id: int
    nickname: str
    profile_image_url: str | None
    status_message: str | None
    is_friend: bool


class ProfileUpdate(BaseModel):
    nickname: str | None = Field(None, min_length=1, max_length=100)
    profile_image_url: str | None = Field(None, max_length=2048)
    status_message: str | None = Field(None, max_length=255)

    @field_validator("nickname")
    @classmethod
    def nickname_not_blank(cls, v: str | None) -> str | None:
        if v is not None and not v.strip():
            raise ValueError("nickname must not be blank")
        return v

    @field_validator("profile_image_url")
    @classmethod
    def image_url_scheme(cls, v: str | None) -> str | None:
        # javascript:/data: 등 클라이언트가 그대로 렌더링할 수 있는 스킴을 막는다
        if v is not None and not v.lower().startswith(("http://", "https://")):
            raise ValueError("profile_image_url must be http(s)")
        return v


class UserSearchResult(BaseModel):
    user_id: int
    nickname: str
    profile_image_url: str | None
    is_friend: bool


class FriendRequestCreate(BaseModel):
    target_user_id: int


class FriendRequestResponse(BaseModel):
    request_id: int
    requester_id: int
    target_user_id: int
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


class ReceivedFriendRequest(BaseModel):
    request_id: int
    requester_id: int
    requester_nickname: str
    requester_profile_image_url: str | None
    created_at: datetime


class FriendResponse(BaseModel):
    user_id: int
    nickname: str
    profile_image_url: str | None
    status_message: str | None
    current_room_id: int | None = None
