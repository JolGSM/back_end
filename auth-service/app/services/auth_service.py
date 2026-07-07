from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session
from jose import jwt, JWTError
from passlib.context import CryptContext
from app.core.config import settings
from app.core.exceptions import AuthEmailDuplicated, AuthInvalidCredentials, AuthTokenInvalid
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserCreate, TokenResponse, UserResponse

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class AuthService:
    def __init__(self, db: Session):
        self.repo = UserRepository(db)

    def signup(self, payload: UserCreate) -> UserResponse:
        if self.repo.get_by_email(payload.email):
            raise AuthEmailDuplicated()
        password_hash = pwd_context.hash(payload.password)
        user = self.repo.create(payload.email, password_hash, payload.nickname)
        return UserResponse.model_validate(user)

    def login(self, email: str, password: str) -> TokenResponse:
        user = self.repo.get_by_email(email)
        if not user or not pwd_context.verify(password, user.password_hash):
            raise AuthInvalidCredentials()
        access_token = self._create_token(user.user_id, minutes=settings.jwt_access_expire_minutes)
        refresh_token = self._create_token(user.user_id, days=settings.jwt_refresh_expire_days)
        return TokenResponse(access_token=access_token, refresh_token=refresh_token)

    def refresh(self, refresh_token: str) -> TokenResponse:
        try:
            payload = jwt.decode(refresh_token, settings.jwt_secret_key, algorithms=["HS256"])
            user_id = payload["user_id"]
        except JWTError:
            raise AuthTokenInvalid()
        access_token = self._create_token(user_id, minutes=settings.jwt_access_expire_minutes)
        new_refresh_token = self._create_token(user_id, days=settings.jwt_refresh_expire_days)
        return TokenResponse(access_token=access_token, refresh_token=new_refresh_token)

    def _create_token(self, user_id: int, minutes: int = 0, days: int = 0) -> str:
        expire = datetime.now(timezone.utc) + timedelta(minutes=minutes, days=days)
        return jwt.encode(
            {"user_id": user_id, "exp": expire},
            settings.jwt_secret_key,
            algorithm="HS256",
        )
