from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.schemas.user import OAuthCallbackRequest, OAuthUrlResponse, TokenResponse, RefreshRequest
from app.schemas.common import SuccessResponse
from app.services.auth_service import AuthService
from app.core.security import get_current_user
from app.core.config import settings

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.get("/oauth/url", response_model=SuccessResponse[OAuthUrlResponse])
def get_oauth_url():
    url = (
        f"{settings.datagsm_oauth_base_url}/v1/oauth/authorize"
        f"?client_id={settings.datagsm_client_id}"
        f"&redirect_uri={settings.datagsm_redirect_uri}"
        f"&response_type=code"
        f"&scope=self:read"
    )
    return SuccessResponse(data=OAuthUrlResponse(url=url))


@router.post("/oauth/callback", response_model=SuccessResponse[TokenResponse])
async def oauth_callback(payload: OAuthCallbackRequest, db: Session = Depends(get_db)):
    service = AuthService(db)
    result = await service.oauth_callback(payload.code)
    return SuccessResponse(data=result)


@router.post("/logout", response_model=SuccessResponse[dict])
def logout(user_id: int = Depends(get_current_user)):
    return SuccessResponse(data={"message": "로그아웃 되었습니다."})


@router.post("/refresh", response_model=SuccessResponse[TokenResponse])
def refresh(payload: RefreshRequest, db: Session = Depends(get_db)):
    service = AuthService(db)
    result = service.refresh(payload.refresh_token)
    return SuccessResponse(data=result)
