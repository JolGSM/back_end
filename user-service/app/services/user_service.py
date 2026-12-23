from sqlalchemy.orm import Session
from app.core.exceptions import (
    UserNotFound, FriendRequestSelf, FriendRequestDuplicated, FriendRequestNotFound,
)
from app.repositories.user_repository import UserRepository
from app.schemas.user import (
    ProfileResponse, OtherProfileResponse, ProfileUpdate, UserSearchResult,
    FriendRequestCreate, FriendRequestResponse, ReceivedFriendRequest, FriendResponse,
)


class UserService:
    def __init__(self, db: Session):
        self.repo = UserRepository(db)

    def get_or_create_profile(self, user_id: int, nickname: str) -> ProfileResponse:
        user = self.repo.get_by_id(user_id)
        if not user:
            user = self.repo.create(user_id, nickname)
        return ProfileResponse.model_validate(user)

    def update_profile(self, user_id: int, payload: ProfileUpdate) -> ProfileResponse:
        user = self.repo.get_by_id(user_id)
        if not user:
            raise UserNotFound()
        update_data = {k: v for k, v in payload.model_dump().items() if v is not None}
        user = self.repo.update(user, **update_data)
        return ProfileResponse.model_validate(user)

    def set_profile_image_url(self, user_id: int, url: str) -> ProfileResponse:
        user = self.repo.get_by_id(user_id)
        if not user:
            raise UserNotFound()
        user = self.repo.update(user, profile_image_url=url)
        return ProfileResponse.model_validate(user)

    def clear_profile_image(self, user_id: int) -> ProfileResponse:
        user = self.repo.get_by_id(user_id)
        if not user:
            raise UserNotFound()
        user = self.repo.update(user, profile_image_url=None)
        return ProfileResponse.model_validate(user)

    def get_other_profile(self, viewer_id: int, target_id: int) -> OtherProfileResponse:
        user = self.repo.get_by_id(target_id)
        if not user:
            raise UserNotFound()
        is_friend = self.repo.is_friend(viewer_id, target_id)
        return OtherProfileResponse(
            user_id=user.user_id,
            nickname=user.nickname,
            profile_image_url=user.profile_image_url,
            status_message=user.status_message,
            is_friend=is_friend,
        )

    def search_users(self, viewer_id: int, nickname: str) -> list[UserSearchResult]:
        users = self.repo.search_by_nickname(nickname)
        result = []
        for u in users:
            if u.user_id == viewer_id:
                continue
            result.append(UserSearchResult(
                user_id=u.user_id,
                nickname=u.nickname,
                profile_image_url=u.profile_image_url,
                is_friend=self.repo.is_friend(viewer_id, u.user_id),
            ))
        return result

    def send_friend_request(self, requester_id: int, payload: FriendRequestCreate) -> FriendRequestResponse:
        target_id = payload.target_user_id
        if requester_id == target_id:
            raise FriendRequestSelf()
        if not self.repo.get_by_id(target_id):
            raise UserNotFound()
        if self.repo.is_friend(requester_id, target_id):
            raise FriendRequestDuplicated()
        if self.repo.has_pending_request(requester_id, target_id):
            raise FriendRequestDuplicated()
        req = self.repo.create_friend_request(requester_id, target_id)
        return FriendRequestResponse.model_validate(req)

    def get_received_requests(self, user_id: int) -> list[ReceivedFriendRequest]:
        requests = self.repo.get_received_requests(user_id)
        result = []
        for req in requests:
            requester = self.repo.get_by_id(req.requester_id)
            result.append(ReceivedFriendRequest(
                request_id=req.request_id,
                requester_id=req.requester_id,
                requester_nickname=requester.nickname if requester else f"user_{req.requester_id}",
                requester_profile_image_url=requester.profile_image_url if requester else None,
                created_at=req.created_at,
            ))
        return result

    def accept_request(self, user_id: int, request_id: int) -> None:
        req = self.repo.get_friend_request(request_id)
        if not req or req.target_user_id != user_id or req.status != "pending":
            raise FriendRequestNotFound()
        self.repo.accept_friend_request(req)

    def reject_request(self, user_id: int, request_id: int) -> None:
        req = self.repo.get_friend_request(request_id)
        if not req or req.target_user_id != user_id or req.status != "pending":
            raise FriendRequestNotFound()
        self.repo.update_request_status(req, "rejected")

    def get_friends(self, user_id: int) -> list[FriendResponse]:
        friends = self.repo.get_friends(user_id)
        return [
            FriendResponse(
                user_id=f.user_id,
                nickname=f.nickname,
                profile_image_url=f.profile_image_url,
                status_message=f.status_message,
                current_room_id=None,
            )
            for f in friends
        ]

    def delete_friend(self, user_id: int, friend_id: int) -> None:
        if not self.repo.is_friend(user_id, friend_id):
            raise UserNotFound()
        self.repo.delete_friendship(user_id, friend_id)
