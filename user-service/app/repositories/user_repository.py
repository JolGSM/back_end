from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.models.user import User
from app.models.friend_request import FriendRequest
from app.models.friendship import Friendship


class UserRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, user_id: int) -> User | None:
        return self.db.query(User).filter(User.user_id == user_id).first()

    def create(self, user_id: int, nickname: str) -> User:
        user = User(user_id=user_id, nickname=nickname)
        self.db.add(user)
        try:
            self.db.commit()
        except IntegrityError:
            # 동시 최초 조회로 다른 요청이 먼저 만든 경우
            self.db.rollback()
            return self.get_by_id(user_id)
        self.db.refresh(user)
        return user

    def update(self, user: User, **kwargs) -> User:
        for k, v in kwargs.items():
            if v is not None:
                setattr(user, k, v)
        self.db.commit()
        self.db.refresh(user)
        return user

    def search_by_nickname(self, nickname: str, limit: int = 20) -> list[User]:
        return (
            self.db.query(User)
            .filter(User.nickname.contains(nickname, autoescape=True))
            .limit(limit)
            .all()
        )

    def is_friend(self, user_id: int, friend_id: int) -> bool:
        return (
            self.db.query(Friendship)
            .filter(Friendship.user_id == user_id, Friendship.friend_id == friend_id)
            .first()
        ) is not None

    def get_friends(self, user_id: int) -> list[User]:
        friend_ids = (
            self.db.query(Friendship.friend_id)
            .filter(Friendship.user_id == user_id)
            .all()
        )
        ids = [fid for (fid,) in friend_ids]
        if not ids:
            return []
        return self.db.query(User).filter(User.user_id.in_(ids)).all()

    def delete_friendship(self, user_id: int, friend_id: int) -> None:
        self.db.query(Friendship).filter(
            Friendship.user_id == user_id, Friendship.friend_id == friend_id
        ).delete()
        self.db.query(Friendship).filter(
            Friendship.user_id == friend_id, Friendship.friend_id == user_id
        ).delete()
        self.db.commit()

    def accept_friend_request(self, req: FriendRequest) -> None:
        # 상태 변경과 양방향 친구 관계 생성을 한 트랜잭션으로 처리한다
        req.status = "accepted"
        for a, b in ((req.requester_id, req.target_user_id), (req.target_user_id, req.requester_id)):
            if not self.is_friend(a, b):
                self.db.add(Friendship(user_id=a, friend_id=b))
        self.db.commit()

    def get_friend_request(self, request_id: int) -> FriendRequest | None:
        return self.db.query(FriendRequest).filter(FriendRequest.request_id == request_id).first()

    def has_pending_request(self, requester_id: int, target_user_id: int) -> bool:
        from sqlalchemy import or_, and_
        return (
            self.db.query(FriendRequest)
            .filter(
                FriendRequest.status == "pending",
                or_(
                    and_(
                        FriendRequest.requester_id == requester_id,
                        FriendRequest.target_user_id == target_user_id,
                    ),
                    and_(
                        FriendRequest.requester_id == target_user_id,
                        FriendRequest.target_user_id == requester_id,
                    ),
                ),
            )
            .first()
        ) is not None

    def create_friend_request(self, requester_id: int, target_user_id: int) -> FriendRequest:
        # (requester, target) 유니크 제약 때문에, 거절/삭제 후 재요청은 기존 행을 pending 으로 되살린다
        req = (
            self.db.query(FriendRequest)
            .filter(FriendRequest.requester_id == requester_id, FriendRequest.target_user_id == target_user_id)
            .first()
        )
        if req:
            req.status = "pending"
        else:
            req = FriendRequest(requester_id=requester_id, target_user_id=target_user_id)
            self.db.add(req)
        self.db.commit()
        self.db.refresh(req)
        return req

    def get_received_requests(self, user_id: int) -> list[FriendRequest]:
        return (
            self.db.query(FriendRequest)
            .filter(FriendRequest.target_user_id == user_id, FriendRequest.status == "pending")
            .all()
        )

    def update_request_status(self, req: FriendRequest, status: str) -> None:
        req.status = status
        self.db.commit()
