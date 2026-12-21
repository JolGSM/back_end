from sqlalchemy.orm import Session
from app.core.exceptions import BlockRuleNotFound, BlockRuleForbidden
from app.models.block_rule import BlockRule
from app.repositories.block_rule_repository import BlockRuleRepository
from app.models.block_rule import BlockRule
from app.schemas.block_rule import BlockRuleCreate, BlockRuleUpdate, BlockRuleResponse

class BlockService:
    def __init__(self, db: Session):
        self.repo = BlockRuleRepository(db)

    def create_rule(self, user_id: int, payload: BlockRuleCreate) -> BlockRuleResponse:
        rule = self.repo.create(user_id, payload.url_pattern)
        return BlockRuleResponse.model_validate(rule)

    def get_rules(self, user_id: int) -> list[BlockRuleResponse]:
        rules = self.repo.get_by_user(user_id)
        return [BlockRuleResponse.model_validate(r) for r in rules]

    def update_rule(self, user_id: int, rule_id: int, payload: BlockRuleUpdate) -> BlockRuleResponse:
        rule = self._get_owned_rule(user_id, rule_id)
        changes = payload.model_dump(exclude_unset=True, exclude_none=True)
        if not changes:
            return BlockRuleResponse.model_validate(rule)
        updated = self.repo.update(rule, **changes)
        return BlockRuleResponse.model_validate(updated)

    def delete_rule(self, user_id: int, rule_id: int) -> None:
        rule = self._get_owned_rule(user_id, rule_id)
        self.repo.delete(rule)

    def _get_owned_rule(self, user_id: int, rule_id: int) -> BlockRule:
        rule = self.repo.get_by_id(rule_id)
        if not rule:
            raise BlockRuleNotFound()
        if rule.user_id != user_id:
            raise BlockRuleForbidden()
        return rule
