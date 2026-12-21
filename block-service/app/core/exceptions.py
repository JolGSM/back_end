class JolGsmException(Exception):
    def __init__(self, code: str, message: str, status_code: int = 400):
        self.code = code
        self.message = message
        self.status_code = status_code

class BlockRuleNotFound(JolGsmException):
    def __init__(self):
        super().__init__(
            code="BLOCK_RULE_NOT_FOUND",
            message="차단 규칙을 찾을 수 없습니다.",
            status_code=404
        )

class BlockRuleForbidden(JolGsmException):
    def __init__(self):
        super().__init__(
            code="BLOCK_RULE_FORBIDDEN",
            message="해당 차단 규칙에 접근 권한이 없습니다.",
            status_code=403
        )

class BlockRuleDuplicate(JolGsmException):
    def __init__(self):
        super().__init__(
            code="BLOCK_RULE_DUPLICATE",
            message="이미 등록된 차단 규칙입니다.",
            status_code=409
        )
