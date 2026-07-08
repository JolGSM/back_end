class JolGsmException(Exception):
    def __init__(self, code: str, message: str, status_code: int = 400):
        self.code = code
        self.message = message
        self.status_code = status_code


class SchoolMealNotFound(JolGsmException):
    def __init__(self):
        super().__init__(
            code="SCHOOL_MEAL_NOT_FOUND",
            message="해당 날짜의 급식 정보가 없습니다.",
            status_code=404,
        )


class SchoolTimetableNotFound(JolGsmException):
    def __init__(self):
        super().__init__(
            code="SCHOOL_TIMETABLE_NOT_FOUND",
            message="해당 날짜의 시간표 정보가 없습니다.",
            status_code=404,
        )


class SchoolNeisApiError(JolGsmException):
    def __init__(self):
        super().__init__(
            code="SCHOOL_NEIS_API_ERROR",
            message="NEIS API 호출에 실패했습니다.",
            status_code=502,
        )
