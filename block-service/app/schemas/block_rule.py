from datetime import datetime
from pydantic import BaseModel

class BlockRuleCreate(BaseModel):
    url_pattern: str

class BlockRuleUpdate(BaseModel):
    url_pattern: str | None = None
    is_active: bool | None = None

class BlockRuleResponse(BaseModel):
    rule_id: int
    user_id: int
    url_pattern: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True
