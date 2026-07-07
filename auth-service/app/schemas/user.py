from datetime import datetime
from pydantic import BaseModel


class OAuthCallbackRequest(BaseModel):
    code: str
    code_verifier: str


class OAuthUrlResponse(BaseModel):
    url: str
    code_verifier: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str


class UserResponse(BaseModel):
    user_id: int
    email: str
    nickname: str
    created_at: datetime

    class Config:
        from_attributes = True
