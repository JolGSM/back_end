from sqlalchemy.orm import Session
from app.core.exceptions import RoomNotFound
from app.repositories.room_repository import RoomRepository
from app.schemas.room import RoomCreate, RoomResponse, MessageResponse

class RoomService:
    def __init__(self, db: Session):
        self.repo = RoomRepository(db)

    def create_room(self, owner_id: int, payload: RoomCreate) -> RoomResponse:
        room = self.repo.create(owner_id, payload.name)
        return RoomResponse.model_validate(room)

    def get_rooms(self) -> list[RoomResponse]:
        rooms = self.repo.get_all_active()
        return [RoomResponse.model_validate(r) for r in rooms]

    def get_room(self, room_id: int) -> RoomResponse:
        room = self.repo.get_by_id(room_id)
        if not room:
            raise RoomNotFound()
        return RoomResponse.model_validate(room)

    def get_messages(self, room_id: int) -> list[MessageResponse]:
        room = self.repo.get_by_id(room_id)
        if not room:
            raise RoomNotFound()
        messages = self.repo.get_messages(room_id)
        return [MessageResponse.model_validate(m) for m in messages]
