from datetime import datetime
from pydantic import BaseModel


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
    nickname: str | None = None
    profile_image_url: str | None = None
    status_message: str | None = None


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
