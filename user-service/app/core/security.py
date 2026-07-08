from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt, JWTError
from app.core.config import settings

bearer_scheme = HTTPBearer()


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)) -> int:
    token = credentials.credentials
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=["HS256"])
        return payload["user_id"]
    except (JWTError, KeyError):
        raise HTTPException(status_code=401, detail="유효하지 않은 토큰입니다.")


def get_jwt_payload(credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)) -> dict:
    token = credentials.credentials
    try:
        return jwt.decode(token, settings.jwt_secret_key, algorithms=["HS256"])
    except (JWTError, KeyError):
        raise HTTPException(status_code=401, detail="유효하지 않은 토큰입니다.")
