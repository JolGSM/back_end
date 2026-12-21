class JolGsmException(Exception):
    def __init__(self, code: str, message: str, status_code: int = 400):
        self.code = code
        self.message = message
        self.status_code = status_code


class RoomVideoUnavailable(JolGsmException):
    def __init__(self):
        super().__init__(
            code="ROOM_VIDEO_UNAVAILABLE",
            message="화상 서비스에 연결할 수 없습니다.",
            status_code=503,
        )


class RoomNotFound(JolGsmException):
    def __init__(self):
        super().__init__(
            code="ROOM_NOT_FOUND",
            message="방을 찾을 수 없습니다.",
            status_code=404,
        )


class RoomForbidden(JolGsmException):
    def __init__(self):
        super().__init__(
            code="ROOM_FORBIDDEN",
            message="해당 방에 접근 권한이 없습니다.",
            status_code=403,
        )


class RoomPasswordRequired(JolGsmException):
    def __init__(self):
        super().__init__(
            code="ROOM_PASSWORD_REQUIRED",
            message="비공개 방에는 비밀번호가 필요합니다.",
            status_code=400,
        )


class RoomInvalidPassword(JolGsmException):
    def __init__(self):
        super().__init__(
            code="ROOM_INVALID_PASSWORD",
            message="비밀번호가 일치하지 않습니다.",
            status_code=403,
        )


class RoomInviteNotFriend(JolGsmException):
    def __init__(self):
        super().__init__(
            code="ROOM_INVITE_NOT_FRIEND",
            message="친구 관계인 사용자에게만 초대할 수 있습니다.",
            status_code=403,
        )


class RoomInviteNotParticipant(JolGsmException):
    def __init__(self):
        super().__init__(
            code="ROOM_INVITE_NOT_PARTICIPANT",
            message="방에 참여 중인 사용자만 초대할 수 있습니다.",
            status_code=403,
        )


class RoomFull(JolGsmException):
    def __init__(self):
        super().__init__(
            code="ROOM_FULL",
            message="방이 가득 찼습니다. (최대 9명)",
            status_code=409,
        )


class RoomTooManyAttempts(JolGsmException):
    def __init__(self):
        super().__init__(
            code="ROOM_TOO_MANY_ATTEMPTS",
            message="비밀번호를 너무 많이 틀렸습니다. 잠시 후 다시 시도해주세요.",
            status_code=429,
        )
