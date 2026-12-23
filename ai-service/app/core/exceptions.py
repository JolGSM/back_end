class JolGsmException(Exception):
    def __init__(self, code: str, message: str, status_code: int = 400):
        self.code = code
        self.message = message
        self.status_code = status_code


class CvEventNotFound(JolGsmException):
    def __init__(self):
        super().__init__(code="CV_EVENT_NOT_FOUND", message="이벤트를 찾을 수 없습니다.", status_code=404)


class CvSessionNotFound(JolGsmException):
    def __init__(self):
        super().__init__(code="CV_SESSION_NOT_FOUND", message="해당 세션의 CV 데이터가 없습니다.", status_code=404)


class CvForbidden(JolGsmException):
    def __init__(self):
        super().__init__(code="CV_FORBIDDEN", message="다른 사용자의 CV 데이터에는 접근할 수 없습니다.", status_code=403)


class LlmFeedbackNotFound(JolGsmException):
    def __init__(self):
        super().__init__(code="LLM_FEEDBACK_NOT_FOUND", message="피드백을 찾을 수 없습니다.", status_code=404)


class AiServiceUnavailable(JolGsmException):
    def __init__(self, reason: str = ""):
        super().__init__(
            code="AI_SERVICE_UNAVAILABLE",
            message=f"AI 서비스를 사용할 수 없습니다. {reason}".strip(),
            status_code=503,
        )


class AiNotConfigured(JolGsmException):
    def __init__(self):
        super().__init__(
            code="AI_NOT_CONFIGURED",
            message="ANTHROPIC_API_KEY가 설정되지 않았습니다.",
            status_code=503,
        )


class ChatbotUnavailable(JolGsmException):
    def __init__(self):
        super().__init__(
            code="CHATBOT_UNAVAILABLE",
            message="챗봇이 지금 답할 수 없어요. 잠시 후 다시 시도해 주세요.",
            status_code=503,
        )


class ChatbotRateLimited(JolGsmException):
    def __init__(self):
        super().__init__(
            code="CHATBOT_RATE_LIMITED",
            message="질문이 너무 많아요. 1분 뒤에 다시 시도해 주세요.",
            status_code=429,
        )


class FeedbackSessionNotEnded(JolGsmException):
    def __init__(self):
        super().__init__(
            code="FEEDBACK_SESSION_NOT_ENDED",
            message="아직 끝나지 않은 세션이에요. 세션을 종료한 뒤에 피드백을 만들 수 있어요.",
            status_code=409,
        )


class FeedbackRateLimited(JolGsmException):
    def __init__(self):
        super().__init__(
            code="FEEDBACK_RATE_LIMITED",
            message="피드백 요청이 너무 많아요. 1분 뒤에 다시 시도해 주세요.",
            status_code=429,
        )
