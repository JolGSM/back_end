import hashlib
import base64
import secrets
from urllib.parse import urlencode

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.schemas.user import OAuthCallbackRequest, OAuthUrlResponse, TokenResponse, RefreshRequest, UserResponse
from app.schemas.common import SuccessResponse
from app.services.auth_service import AuthService
from app.core.security import get_current_user
from app.core.config import settings
from app.core.exceptions import AuthTokenInvalid
from app.repositories.user_repository import UserRepository

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.get("/oauth/url", response_model=SuccessResponse[OAuthUrlResponse])
def get_oauth_url():
    code_verifier = secrets.token_urlsafe(32)
    code_challenge = base64.urlsafe_b64encode(
        hashlib.sha256(code_verifier.encode()).digest()
    ).rstrip(b"=").decode()

    params = urlencode({
        "client_id": settings.datagsm_client_id,
        "redirect_uri": settings.datagsm_redirect_uri,
        "response_type": "code",
        "state": secrets.token_urlsafe(32),
        "code_challenge": code_challenge,
        "code_challenge_method": "S256",
    })
    url = f"{settings.datagsm_oauth_base_url}/v1/oauth/authorize?{params}"
    return SuccessResponse(data=OAuthUrlResponse(url=url, code_verifier=code_verifier))


@router.post("/oauth/callback", response_model=SuccessResponse[TokenResponse])
async def oauth_callback(payload: OAuthCallbackRequest, db: Session = Depends(get_db)):
    service = AuthService(db)
    result = await service.oauth_callback(payload.code, payload.code_verifier)
    return SuccessResponse(data=result)


@router.post("/logout", response_model=SuccessResponse[dict])
def logout(user_id: int = Depends(get_current_user)):
    return SuccessResponse(data={})


@router.post("/refresh", response_model=SuccessResponse[TokenResponse])
def refresh(payload: RefreshRequest, db: Session = Depends(get_db)):
    service = AuthService(db)
    result = service.refresh(payload.refresh_token)
    return SuccessResponse(data=result)


@router.get("/me", response_model=SuccessResponse[UserResponse])
def me(user_id: int = Depends(get_current_user), db: Session = Depends(get_db)):
    user = UserRepository(db).get_by_id(user_id)
    if not user:
        raise AuthTokenInvalid()
    return SuccessResponse(data=UserResponse.model_validate(user))
