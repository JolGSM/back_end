class JolGsmException(Exception):
    def __init__(self, code: str, message: str, status_code: int = 400):
        self.code = code
        self.message = message
        self.status_code = status_code

class SessionAlreadyInProgress(JolGsmException):
    def __init__(self):
        super().__init__(
            code="SESSION_ALREADY_IN_PROGRESS",
            message="이미 진행 중인 세션이 있습니다.",
            status_code=409
        )

class SessionNotFound(JolGsmException):
    def __init__(self):
        super().__init__(
            code="SESSION_NOT_FOUND",
            message="세션을 찾을 수 없습니다.",
            status_code=404
        )

class SessionForbidden(JolGsmException):
    def __init__(self):
        super().__init__(
            code="SESSION_FORBIDDEN",
            message="해당 세션에 접근 권한이 없습니다.",
            status_code=403
        )

class SessionNotInProgress(JolGsmException):
    def __init__(self):
        super().__init__(
            code="SESSION_NOT_IN_PROGRESS",
            message="진행 중인 세션이 없습니다.",
            status_code=409
        )
