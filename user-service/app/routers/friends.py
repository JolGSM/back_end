from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.security import get_current_user
from app.db.session import get_db
from app.schemas.common import SuccessResponse
from app.schemas.user import (
    FriendRequestCreate, FriendRequestResponse, ReceivedFriendRequest, FriendResponse,
)
from app.services.user_service import UserService

router = APIRouter(tags=["Friends"])


@router.post("/friends/requests", response_model=SuccessResponse[FriendRequestResponse], status_code=201)
def send_friend_request(
    payload: FriendRequestCreate,
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = UserService(db)
    result = service.send_friend_request(user_id, payload)
    return SuccessResponse(data=result)


@router.get("/friends/requests", response_model=SuccessResponse[list[ReceivedFriendRequest]])
def get_received_requests(
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = UserService(db)
    result = service.get_received_requests(user_id)
    return SuccessResponse(data=result)


@router.post("/friends/requests/{request_id}/accept", response_model=SuccessResponse[dict])
def accept_request(
    request_id: int,
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = UserService(db)
    service.accept_request(user_id, request_id)
    return SuccessResponse(data={})


@router.post("/friends/requests/{request_id}/reject", response_model=SuccessResponse[dict])
def reject_request(
    request_id: int,
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = UserService(db)
    service.reject_request(user_id, request_id)
    return SuccessResponse(data={})


@router.get("/friends", response_model=SuccessResponse[list[FriendResponse]])
def get_friends(
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = UserService(db)
    result = service.get_friends(user_id)
    return SuccessResponse(data=result)


@router.delete("/friends/{friend_id}", response_model=SuccessResponse[dict])
def delete_friend(
    friend_id: int,
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = UserService(db)
    service.delete_friend(user_id, friend_id)
    return SuccessResponse(data={})
