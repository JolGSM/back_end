class JolGsmException(Exception):
    def __init__(self, code: str, message: str, status_code: int = 400):
        self.code = code
        self.message = message
        self.status_code = status_code


class UserNotFound(JolGsmException):
    def __init__(self):
        super().__init__(code="USER_NOT_FOUND", message="사용자를 찾을 수 없습니다.", status_code=404)


class FriendRequestSelf(JolGsmException):
    def __init__(self):
        super().__init__(code="FRIEND_REQUEST_SELF", message="자기 자신에게 친구 요청을 보낼 수 없습니다.", status_code=400)


class FriendRequestDuplicated(JolGsmException):
    def __init__(self):
        super().__init__(code="FRIEND_REQUEST_DUPLICATED", message="이미 요청했거나 이미 친구 관계입니다.", status_code=409)


class FriendRequestNotFound(JolGsmException):
    def __init__(self):
        super().__init__(code="FRIEND_REQUEST_NOT_FOUND", message="친구 요청을 찾을 수 없습니다.", status_code=404)
