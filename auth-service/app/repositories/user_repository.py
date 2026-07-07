from sqlalchemy.orm import Session
from app.models.user import User


class UserRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_datagsm_id(self, datagsm_id: int) -> User | None:
        return self.db.query(User).filter(User.datagsm_id == datagsm_id).first()

    def get_by_id(self, user_id: int) -> User | None:
        return self.db.query(User).filter(User.user_id == user_id).first()

    def create(self, datagsm_id: int, email: str, nickname: str) -> User:
        user = User(datagsm_id=datagsm_id, email=email, nickname=nickname)
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user
