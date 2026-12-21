from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.core.security import get_current_user, get_raw_token
from app.schemas.room import (
    RoomCreate, RoomResponse, RoomListItemResponse, MessageResponse,
    JoinResponse, JoinRequest, InviteCreate, InviteResponse, ReceivedInviteResponse,
)
from app.schemas.common import SuccessResponse
from app.services.room_service import RoomService

router = APIRouter(prefix="/rooms", tags=["Rooms"])


@router.post("", response_model=SuccessResponse[RoomResponse], status_code=201)
def create_room(
    payload: RoomCreate,
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = RoomService(db)
    result = service.create_room(user_id, payload)
    return SuccessResponse(data=result)


@router.get("/invites", response_model=SuccessResponse[list[ReceivedInviteResponse]])
def get_received_invites(
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = RoomService(db)
    result = service.get_received_invites(user_id)
    return SuccessResponse(data=result)


@router.get("", response_model=SuccessResponse[list[RoomListItemResponse]])
def get_rooms(
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = RoomService(db)
    result = service.get_rooms(user_id)
    return SuccessResponse(data=result)


@router.get("/{room_id}", response_model=SuccessResponse[RoomResponse])
def get_room(
    room_id: int,
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = RoomService(db)
    result = service.get_room(room_id)
    return SuccessResponse(data=result)


@router.get("/{room_id}/messages", response_model=SuccessResponse[list[MessageResponse]])
def get_messages(
    room_id: int,
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = RoomService(db)
    result = service.get_messages(room_id, user_id)
    return SuccessResponse(data=result)


@router.post("/{room_id}/join", response_model=SuccessResponse[JoinResponse], status_code=201)
async def join_room(
    room_id: int,
    payload: JoinRequest = JoinRequest(),
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = RoomService(db)
    result = await service.join_room(room_id, user_id, payload.password)
    return SuccessResponse(data=result)


@router.delete("/{room_id}", status_code=204)
async def delete_room(
    room_id: int,
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = RoomService(db)
    await service.delete_room(room_id, user_id)


@router.post("/{room_id}/invites", response_model=SuccessResponse[InviteResponse], status_code=201)
async def create_invite(
    room_id: int,
    payload: InviteCreate,
    user_id: int = Depends(get_current_user),
    token: str = Depends(get_raw_token),
    db: Session = Depends(get_db),
):
    service = RoomService(db)
    result = await service.create_invite(room_id, user_id, payload.friend_user_id, token)
    return SuccessResponse(data=result)
