from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.schemas.user import UserCreate, LoginRequest, TokenResponse, RefreshRequest, UserResponse
from app.schemas.common import SuccessResponse
from app.services.auth_service import AuthService
from app.core.security import get_current_user

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/signup", response_model=SuccessResponse[UserResponse], status_code=201)
def signup(payload: UserCreate, db: Session = Depends(get_db)):
    service = AuthService(db)
    result = service.signup(payload)
    return SuccessResponse(data=result)


@router.post("/login", response_model=SuccessResponse[TokenResponse])
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    service = AuthService(db)
    result = service.login(payload.email, payload.password)
    return SuccessResponse(data=result)


@router.post("/logout", response_model=SuccessResponse[dict])
def logout(user_id: int = Depends(get_current_user)):
    return SuccessResponse(data={"message": "로그아웃 되었습니다."})


@router.post("/refresh", response_model=SuccessResponse[TokenResponse])
def refresh(payload: RefreshRequest, db: Session = Depends(get_db)):
    service = AuthService(db)
    result = service.refresh(payload.refresh_token)
    return SuccessResponse(data=result)
