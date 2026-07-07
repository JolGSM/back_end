class JolGsmException(Exception):
    def __init__(self, code: str, message: str, status_code: int = 400):
        self.code = code
        self.message = message
        self.status_code = status_code


class AuthTokenInvalid(JolGsmException):
    def __init__(self):
        super().__init__(
            code="AUTH_TOKEN_INVALID",
            message="유효하지 않은 토큰입니다.",
            status_code=401,
        )


class DashboardServiceUnavailable(JolGsmException):
    def __init__(self, service: str):
        super().__init__(
            code="DASHBOARD_SERVICE_UNAVAILABLE",
            message=f"{service} 서비스에 연결할 수 없습니다.",
            status_code=503,
        )
