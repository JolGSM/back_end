from datetime import datetime
from pydantic import BaseModel, ConfigDict, field_validator
from app.core.domain import normalize_domain

def _validated_domain(value: str) -> str:
    normalized = normalize_domain(value)
    if normalized is None:
        raise ValueError(
            "차단할 수 있는 도메인이 아닙니다. "
            "예: youtube.com, https://www.youtube.com/"
        )
    return normalized

class BlockRuleCreate(BaseModel):
    url_pattern: str

    @field_validator("url_pattern")
    @classmethod
    def normalize(cls, value: str) -> str:
        return _validated_domain(value)

class BlockRuleUpdate(BaseModel):
    url_pattern: str | None = None
    is_active: bool | None = None

    @field_validator("url_pattern")
    @classmethod
    def normalize(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _validated_domain(value)

class BlockRuleResponse(BaseModel):
    rule_id: int
    user_id: int
    url_pattern: str
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
