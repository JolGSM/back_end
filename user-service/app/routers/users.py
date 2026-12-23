import os
import time

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy.orm import Session
from starlette.responses import FileResponse

from app.core.security import get_current_user, get_jwt_payload
from app.db.session import get_db
from app.schemas.common import SuccessResponse
from app.schemas.user import ProfileResponse, OtherProfileResponse, ProfileUpdate, UserSearchResult
from app.services.user_service import UserService

UPLOAD_DIR = "/app/uploads/avatars"
ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAX_SIZE = 5 * 1024 * 1024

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


@router.post("/me/profile-image", response_model=SuccessResponse[ProfileResponse])
async def upload_profile_image(
    file: UploadFile = File(...),
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail="이미지 파일(JPEG/PNG/WebP)만 허용합니다.")
    data = await file.read()
    if len(data) > MAX_SIZE:
        raise HTTPException(status_code=400, detail="5MB 이하 파일만 허용합니다.")

    ext = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}[file.content_type]
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    for f in os.listdir(UPLOAD_DIR):
        if f.startswith(f"{user_id}."):
            os.remove(os.path.join(UPLOAD_DIR, f))

    with open(os.path.join(UPLOAD_DIR, f"{user_id}.{ext}"), "wb") as fp:
        fp.write(data)

    version = int(time.time())
    url = f"/users/{user_id}/profile-image?v={version}"
    service = UserService(db)
    result = service.update_profile(user_id, ProfileUpdate(profile_image_url=url))
    return SuccessResponse(data=result)


@router.delete("/me/profile-image", response_model=SuccessResponse[ProfileResponse])
def delete_profile_image(
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if os.path.exists(UPLOAD_DIR):
        for f in os.listdir(UPLOAD_DIR):
            if f.startswith(f"{user_id}."):
                os.remove(os.path.join(UPLOAD_DIR, f))
    service = UserService(db)
    result = service.clear_profile_image(user_id)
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


@router.get("/{user_id}/profile-image", include_in_schema=False)
def get_profile_image(user_id: int):
    if os.path.exists(UPLOAD_DIR):
        for f in os.listdir(UPLOAD_DIR):
            if f.startswith(f"{user_id}."):
                mime = {"jpg": "image/jpeg", "png": "image/png", "webp": "image/webp"}.get(f.rsplit(".", 1)[-1], "image/jpeg")
                return FileResponse(os.path.join(UPLOAD_DIR, f), media_type=mime)
    raise HTTPException(status_code=404, detail="프로필 사진이 없습니다.")


@router.get("/{target_user_id}", response_model=SuccessResponse[OtherProfileResponse])
def get_user_profile(
    target_user_id: int,
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = UserService(db)
    result = service.get_other_profile(user_id, target_user_id)
    return SuccessResponse(data=result)
