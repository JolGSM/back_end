from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.core.security import get_current_user, get_jwt_payload
from app.db.session import get_db
from app.schemas.common import SuccessResponse
from app.schemas.user import ProfileResponse, OtherProfileResponse, ProfileUpdate, UserSearchResult
from app.services.user_service import UserService

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=SuccessResponse[ProfileResponse])
def get_my_profile(
    payload: dict = Depends(get_jwt_payload),
    db: Session = Depends(get_db),
):
    service = UserService(db)
    result = service.get_or_create_profile(
        user_id=payload["user_id"],
        nickname=str(payload.get("nickname") or f"user_{payload['user_id']}")[:100],
    )
    return SuccessResponse(data=result)


@router.patch("/me", response_model=SuccessResponse[ProfileResponse])
def update_my_profile(
    body: ProfileUpdate,
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = UserService(db)
    result = service.update_profile(user_id, body)
    return SuccessResponse(data=result)


@router.get("/search", response_model=SuccessResponse[list[UserSearchResult]])
def search_users(
    nickname: str = Query(..., min_length=1, max_length=100),
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = UserService(db)
    result = service.search_users(user_id, nickname)
    return SuccessResponse(data=result)


@router.get("/{target_user_id}", response_model=SuccessResponse[OtherProfileResponse])
def get_user_profile(
    target_user_id: int,
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = UserService(db)
    result = service.get_other_profile(user_id, target_user_id)
    return SuccessResponse(data=result)
