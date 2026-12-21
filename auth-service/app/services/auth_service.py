from datetime import datetime, timedelta, timezone
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from jose import jwt, JWTError
from app.core.config import settings
from app.core.exceptions import AuthTokenInvalid, AuthNotGsmStudent, AuthOAuthFailed
from app.clients import datagsm_client
from app.repositories.user_repository import UserRepository
from app.schemas.user import TokenResponse


class AuthService:
    def __init__(self, db: Session):
        self.repo = UserRepository(db)

    async def oauth_callback(self, code: str, code_verifier: str) -> TokenResponse:
        datagsm_access_token = await datagsm_client.exchange_code(code, code_verifier)
        userinfo = await datagsm_client.get_userinfo(datagsm_access_token)

        if not userinfo.get("isStudent"):
            raise AuthNotGsmStudent()

        try:
            datagsm_id = userinfo["id"]
            email = userinfo["email"]
            nickname = str(userinfo["student"]["name"])[:50]  # column is String(50)
        except (KeyError, TypeError):
            raise AuthOAuthFailed()

        user = self.repo.get_by_datagsm_id(datagsm_id)
        if not user:
            try:
                user = self.repo.create(datagsm_id=datagsm_id, email=email, nickname=nickname)
            except IntegrityError:
                # concurrent first login for the same account, or email already taken
                self.repo.db.rollback()
                user = self.repo.get_by_datagsm_id(datagsm_id)
                if not user:
                    raise AuthOAuthFailed()

        access_token = self._create_token(user.user_id, nickname=nickname, minutes=settings.jwt_access_expire_minutes)
        refresh_token = self._create_token(user.user_id, "refresh", nickname=nickname, days=settings.jwt_refresh_expire_days)
        return TokenResponse(access_token=access_token, refresh_token=refresh_token)

    def refresh(self, refresh_token: str) -> TokenResponse:
        try:
            payload = jwt.decode(refresh_token, settings.jwt_secret_key, algorithms=["HS256"], options={"require_exp": True})
            if payload.get("type") == "access":  # untyped = legacy refresh token
                raise AuthTokenInvalid()
            user_id = payload["user_id"]
            nickname = payload.get("nickname", "")
        except (JWTError, KeyError):
            raise AuthTokenInvalid()
        if not nickname:
            # 닉네임이 없던 시절에 발급된 refresh token 은 DB 에서 보충한다
            user = self.repo.get_by_id(user_id)
            if not user:
                raise AuthTokenInvalid()
            nickname = user.nickname
        access_token = self._create_token(user_id, nickname=nickname, minutes=settings.jwt_access_expire_minutes)
        new_refresh_token = self._create_token(user_id, "refresh", nickname=nickname, days=settings.jwt_refresh_expire_days)
        return TokenResponse(access_token=access_token, refresh_token=new_refresh_token)

    def _create_token(self, user_id: int, kind: str = "access", nickname: str = "", minutes: int = 0, days: int = 0) -> str:
        expire = datetime.now(timezone.utc) + timedelta(minutes=minutes, days=days)
        payload: dict = {"user_id": user_id, "type": kind, "exp": expire}
        if nickname:
            payload["nickname"] = nickname
        return jwt.encode(payload, settings.jwt_secret_key, algorithm="HS256")
