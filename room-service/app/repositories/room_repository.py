from datetime import datetime, timezone
from sqlalchemy.orm import Session
from app.models.room import Room
from app.models.message import Message
from app.models.room_invite import RoomInvite


class RoomRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, room_id: int) -> Room | None:
        return self.db.query(Room).filter(Room.room_id == room_id).first()

    def get_for_update(self, room_id: int) -> Room | None:
        return self.db.query(Room).filter(Room.room_id == room_id).with_for_update().first()

    def increment_participant_count(self, room: Room) -> None:
        room.participant_count += 1
        self.db.commit()

    def decrement_participant_count(self, room_id: int) -> None:
        room = self.db.query(Room).filter(Room.room_id == room_id).first()
        if room and room.participant_count > 0:
            room.participant_count -= 1
            self.db.commit()

    def get_all_active(self) -> list[Room]:
        return self.db.query(Room).filter(Room.is_active == True).all()

    def create(self, owner_id: int, name: str, is_private: bool, password_hash: str | None) -> Room:
        room = Room(owner_id=owner_id, name=name, is_private=is_private, password_hash=password_hash)
        self.db.add(room)
        self.db.commit()
        self.db.refresh(room)
        return room

    def get_messages(self, room_id: int) -> list[Message]:
        # 최신 500건만 (무제한 조회 방지), 오래된 순으로 반환
        rows = (
            self.db.query(Message).filter(Message.room_id == room_id)
            .order_by(Message.message_id.desc()).limit(500).all()
        )
        return rows[::-1]

    def save_message(self, room_id: int, user_id: int, content: str) -> Message:
        message = Message(room_id=room_id, user_id=user_id, content=content)
        self.db.add(message)
        self.db.commit()
        self.db.refresh(message)
        return message

    def deactivate(self, room: Room) -> None:
        room.is_active = False
        self.db.commit()

    def delete(self, room: Room) -> None:
        # 방이 사라지면 그 방으로 온 초대도 함께 지운다 (받은 초대 목록에 죽은 초대가 남지 않게)
        self.db.query(RoomInvite).filter(RoomInvite.room_id == room.room_id).delete()
        self.db.delete(room)
        self.db.commit()

    def create_invite(self, room_id: int, room_name: str, inviter_id: int,
                      invitee_id: int, inviter_nickname: str) -> RoomInvite:
        invite = RoomInvite(
            room_id=room_id,
            room_name=room_name,
            inviter_id=inviter_id,
            invitee_id=invitee_id,
            inviter_nickname=inviter_nickname,
        )
        self.db.add(invite)
        self.db.commit()
        self.db.refresh(invite)
        return invite

    def has_valid_invite(self, room_id: int, invitee_id: int) -> bool:
        now = datetime.now(timezone.utc)
        return (
            self.db.query(RoomInvite)
            .filter(
                RoomInvite.room_id == room_id,
                RoomInvite.invitee_id == invitee_id,
                RoomInvite.status == "pending",
                RoomInvite.expires_at > now,
            )
            .first()
        ) is not None

    def get_pending_invites(self, invitee_id: int) -> list[RoomInvite]:
        now = datetime.now(timezone.utc)
        return (
            self.db.query(RoomInvite)
            .filter(
                RoomInvite.invitee_id == invitee_id,
                RoomInvite.status == "pending",
                RoomInvite.expires_at > now,
            )
            .all()
        )
