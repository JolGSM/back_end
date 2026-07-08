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
            status_code=404
        )

class RoomForbidden(JolGsmException):
    def __init__(self):
        super().__init__(
            code="ROOM_FORBIDDEN",
            message="해당 방에 접근 권한이 없습니다.",
            status_code=403
        )
