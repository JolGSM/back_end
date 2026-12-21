from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt, JWTError
from app.core.config import settings


class _Bearer(HTTPBearer):
    """토큰이 없으면 403 대신 401 을 반환한다(프론트의 토큰 갱신 로직이 401 만 처리)."""

    async def __call__(self, request: Request):
        try:
            return await super().__call__(request)
        except HTTPException:
            raise HTTPException(status_code=401, detail="인증이 필요합니다.", headers={"WWW-Authenticate": "Bearer"})


bearer_scheme = _Bearer()


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)) -> int:
    token = credentials.credentials
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=["HS256"], options={"require_exp": True})
        user_id = payload["user_id"]
    except (JWTError, KeyError):
        raise HTTPException(status_code=401, detail="유효하지 않은 토큰입니다.")
    # refresh 토큰은 API 접근에 쓸 수 없고, user_id 는 정수여야 한다
    if type(user_id) is not int or payload.get("type") == "refresh":
        raise HTTPException(status_code=401, detail="유효하지 않은 토큰입니다.")
    return user_id


def get_raw_token(credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)) -> str:
    return credentials.credentials
