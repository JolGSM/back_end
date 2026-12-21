from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt, JWTError
from app.core.config import settings

bearer_scheme = HTTPBearer()


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)) -> int:
    token = credentials.credentials
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=["HS256"], options={"require_exp": True})
        user_id = payload["user_id"]
        # refresh 토큰으로 API 를 호출할 수 없게 막는다 (auth-service 와 동일 규칙)
        if payload.get("type") == "refresh" or not isinstance(user_id, int) or isinstance(user_id, bool):
            raise KeyError
        return user_id
    except (JWTError, KeyError):
        raise HTTPException(status_code=401, detail="유효하지 않은 토큰입니다.")
