from passlib.context import CryptContext
from sqlalchemy.orm import Session
from app.core.exceptions import (
    RoomNotFound, RoomPasswordRequired, RoomInvalidPassword,
    RoomInviteNotFriend, RoomInviteNotParticipant, RoomFull, RoomForbidden,
)
from app.repositories.room_repository import RoomRepository
from app.schemas.room import (
    RoomCreate, RoomResponse, RoomListItemResponse, ParticipantPreview,
    MessageResponse, JoinResponse, InviteResponse, ReceivedInviteResponse,
)
from app.clients import video_client, user_client

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class RoomService:
    def __init__(self, db: Session):
        self.repo = RoomRepository(db)

    def create_room(self, owner_id: int, payload: RoomCreate) -> RoomResponse:
        if payload.is_private and not payload.password:
            raise RoomPasswordRequired()
        password_hash = pwd_context.hash(payload.password) if payload.password else None
        room = self.repo.create(owner_id, payload.name, payload.is_private, password_hash)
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
                is_private=r.is_private,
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

    async def join_room(self, room_id: int, user_id: int, password: str | None) -> JoinResponse:
        from app.routers.websocket import manager
        room = self.repo.get_by_id(room_id)
        if not room:
            raise RoomNotFound()
        if manager.get_participant_count(room_id) >= 9:
            raise RoomFull()
        if room.is_private:
            if not self.repo.has_valid_invite(room_id, user_id):
                if not password:
                    raise RoomPasswordRequired()
                if not pwd_context.verify(password, room.password_hash):
                    raise RoomInvalidPassword()
        daily_room = video_client.daily_room_name(room.room_id)
        room_url = await video_client.ensure_room(daily_room)
        result = await video_client.create_video_token(daily_room, user_id)
        return JoinResponse(join_token=result["token"], room_url=room_url)

    async def create_invite(self, room_id: int, inviter_id: int,
                            friend_user_id: int, token: str) -> InviteResponse:
        from app.routers.websocket import manager, user_connections
        room = self.repo.get_by_id(room_id)
        if not room:
            raise RoomNotFound()

        participants = manager.get_participants(room_id)
        inviter_info = next((p for p in participants if p["user_id"] == inviter_id), None)
        if not inviter_info:
            raise RoomInviteNotParticipant()

        is_friend = await user_client.is_friend(friend_user_id, token)
        if not is_friend:
            raise RoomInviteNotFriend()

        invite = self.repo.create_invite(
            room_id=room_id,
            room_name=room.name,
            inviter_id=inviter_id,
            invitee_id=friend_user_id,
            inviter_nickname=inviter_info["nickname"],
        )

        # WebSocket 알림 전송 (invitee가 연결된 경우)
        event = {
            "type": "room:invited",
            "invite_id": invite.invite_id,
            "room_id": room_id,
            "room_name": room.name,
            "inviter_id": inviter_id,
            "inviter_nickname": inviter_info["nickname"],
        }
        for ws in user_connections.get(friend_user_id, []):
            try:
                await ws.send_json(event)
            except Exception:
                pass

        return InviteResponse.model_validate(invite)

    def get_received_invites(self, user_id: int) -> list[ReceivedInviteResponse]:
        invites = self.repo.get_pending_invites(user_id)
        return [ReceivedInviteResponse.model_validate(inv) for inv in invites]

    async def delete_room(self, room_id: int, user_id: int) -> None:
        from app.routers.websocket import manager
        room = self.repo.get_by_id(room_id)
        if not room:
            raise RoomNotFound()
        if room.owner_id != user_id:
            raise RoomForbidden()
        await manager.broadcast(room_id, {"type": "room:deleted", "room_id": room_id})
        self.repo.delete(room)
