from sqlalchemy.orm import Session
from app.core.exceptions import RoomNotFound
from app.repositories.room_repository import RoomRepository
from app.schemas.room import RoomCreate, RoomResponse, RoomListItemResponse, ParticipantPreview, MessageResponse, JoinResponse
from app.clients import video_client

class RoomService:
    def __init__(self, db: Session):
        self.repo = RoomRepository(db)

    def create_room(self, owner_id: int, payload: RoomCreate) -> RoomResponse:
        room = self.repo.create(owner_id, payload.name)
        return RoomResponse.model_validate(room)

    def get_rooms(self) -> list[RoomListItemResponse]:
        from app.routers.websocket import manager
        rooms = self.repo.get_all_active()
        result = []
        for r in rooms:
            previews = [ParticipantPreview(**p) for p in manager.get_participants(r.room_id)[:5]]
            result.append(RoomListItemResponse(
                room_id=r.room_id,
                owner_id=r.owner_id,
                name=r.name,
                is_active=r.is_active,
                created_at=r.created_at,
                participant_count=manager.get_participant_count(r.room_id),
                participants_preview=previews,
            ))
        return result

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

    async def join_room(self, room_id: int) -> JoinResponse:
        room = self.repo.get_by_id(room_id)
        if not room:
            raise RoomNotFound()
        result = await video_client.create_video_token(room.name)
        return JoinResponse(join_token=result["token"])
