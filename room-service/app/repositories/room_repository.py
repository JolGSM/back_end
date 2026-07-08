from sqlalchemy.orm import Session
from app.models.room import Room
from app.models.message import Message

class RoomRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, room_id: int) -> Room | None:
        return self.db.query(Room).filter(Room.room_id == room_id).first()

    def get_all_active(self) -> list[Room]:
        return self.db.query(Room).filter(Room.is_active == True).all()

    def create(self, owner_id: int, name: str) -> Room:
        room = Room(owner_id=owner_id, name=name)
        self.db.add(room)
        self.db.commit()
        self.db.refresh(room)
        return room

    def get_messages(self, room_id: int) -> list[Message]:
        return self.db.query(Message).filter(Message.room_id == room_id).all()

    def save_message(self, room_id: int, user_id: int, content: str) -> Message:
        message = Message(room_id=room_id, user_id=user_id, content=content)
        self.db.add(message)
        self.db.commit()
        self.db.refresh(message)
        return message

    def deactivate(self, room: Room) -> None:
        room.is_active = False
        self.db.commit()
