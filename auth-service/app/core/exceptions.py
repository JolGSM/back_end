class JolGsmException(Exception):
    def __init__(self, code: str, message: str, status_code: int = 400):
        self.code = code
        self.message = message
        self.status_code = status_code

class AuthEmailDuplicated(JolGsmException):
    def __init__(self):
        super().__init__(
            code="AUTH_EMAIL_DUPLICATED",
            message="이미 사용 중인 이메일입니다.",
            status_code=409
        )

class AuthInvalidCredentials(JolGsmException):
    def __init__(self):
        super().__init__(
            code="AUTH_INVALID_CREDENTIALS",
            message="이메일 또는 비밀번호가 올바르지 않습니다.",
            status_code=401
        )

class AuthTokenInvalid(JolGsmException):
    def __init__(self):
        super().__init__(
            code="AUTH_TOKEN_INVALID",
            message="유효하지 않은 토큰입니다.",
            status_code=401,
        )


class AuthOAuthFailed(JolGsmException):
    def __init__(self):
        super().__init__(
            code="AUTH_OAUTH_FAILED",
            message="DataGSM 인증에 실패했습니다.",
            status_code=401,
        )


class AuthNotGsmStudent(JolGsmException):
    def __init__(self):
        super().__init__(
            code="AUTH_NOT_GSM_STUDENT",
            message="GSM 재학생만 이용할 수 있습니다.",
            status_code=403,
        )
