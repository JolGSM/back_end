from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.core.security import get_current_user
from app.schemas.room import RoomCreate, RoomResponse, RoomListItemResponse, MessageResponse, JoinResponse
from app.schemas.common import SuccessResponse
from app.services.room_service import RoomService

router = APIRouter(prefix="/rooms", tags=["Rooms"])

@router.post("", response_model=SuccessResponse[RoomResponse], status_code=201)
def create_room(
    payload: RoomCreate,
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = RoomService(db)
    result = service.create_room(user_id, payload)
    return SuccessResponse(data=result)

@router.get("", response_model=SuccessResponse[list[RoomListItemResponse]])
def get_rooms(
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = RoomService(db)
    result = service.get_rooms()
    return SuccessResponse(data=result)

@router.get("/{room_id}", response_model=SuccessResponse[RoomResponse])
def get_room(
    room_id: int,
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = RoomService(db)
    result = service.get_room(room_id)
    return SuccessResponse(data=result)

@router.get("/{room_id}/messages", response_model=SuccessResponse[list[MessageResponse]])
def get_messages(
    room_id: int,
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = RoomService(db)
    result = service.get_messages(room_id)
    return SuccessResponse(data=result)

@router.post("/{room_id}/join", response_model=SuccessResponse[JoinResponse])
async def join_room(
    room_id: int,
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = RoomService(db)
    result = await service.join_room(room_id)
    return SuccessResponse(data=result)
