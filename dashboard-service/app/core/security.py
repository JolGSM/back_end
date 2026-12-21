from fastapi import Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt, JWTError
from app.core.config import settings
from app.core.exceptions import AuthTokenInvalid

bearer_scheme = HTTPBearer()


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)) -> int:
    token = credentials.credentials
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=["HS256"])
        user_id = payload["user_id"]
    except (JWTError, KeyError):
        raise AuthTokenInvalid()
    # refresh 토큰은 API 접근에 쓸 수 없고, user_id 는 정수여야 한다
    if type(user_id) is not int or payload.get("type") == "refresh":
        raise AuthTokenInvalid()
    return user_id


def get_raw_token(credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)) -> str:
    return credentials.credentials
