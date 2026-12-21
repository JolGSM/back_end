class JolGsmException(Exception):
    def __init__(self, code: str, message: str, status_code: int = 400):
        self.code = code
        self.message = message
        self.status_code = status_code

class CalendarEventNotFound(JolGsmException):
    def __init__(self):
        super().__init__(
            code="CALENDAR_EVENT_NOT_FOUND",
            message="일정을 찾을 수 없습니다.",
            status_code=404
        )

class InvalidEventRange(JolGsmException):
    def __init__(self):
        super().__init__(
            code="CALENDAR_INVALID_RANGE",
            message="종료 시간은 시작 시간보다 늦어야 합니다.",
            status_code=400
        )

class CalendarForbidden(JolGsmException):
    def __init__(self):
        super().__init__(
            code="CALENDAR_FORBIDDEN",
            message="해당 일정에 접근 권한이 없습니다.",
            status_code=403
        )
