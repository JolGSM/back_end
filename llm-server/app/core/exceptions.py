class JolGsmException(Exception):
    def __init__(self, code: str, message: str, status_code: int = 400):
        self.code = code
        self.message = message
        self.status_code = status_code


class AiNotConfigured(JolGsmException):
    def __init__(self):
        super().__init__(
            code="AI_NOT_CONFIGURED",
            message="ANTHROPIC_API_KEY가 설정되지 않았습니다.",
            status_code=503,
        )


class AiServiceUnavailable(JolGsmException):
    def __init__(self, reason: str = ""):
        super().__init__(
            code="AI_SERVICE_UNAVAILABLE",
            message=f"AI 서비스를 사용할 수 없습니다. {reason}".strip(),
            status_code=503,
        )


class ValidationError(JolGsmException):
    def __init__(self, message: str):
        super().__init__(code="VALIDATION_ERROR", message=message, status_code=400)
