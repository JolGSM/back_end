from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.core.exceptions import BlockRuleDuplicate
from app.models.block_rule import BlockRule

class BlockRuleRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, rule_id: int) -> BlockRule | None:
        return self.db.query(BlockRule).filter(BlockRule.rule_id == rule_id).first()

    def get_by_user(self, user_id: int) -> list[BlockRule]:
        return self.db.query(BlockRule).filter(BlockRule.user_id == user_id).all()

    def create(self, user_id: int, url_pattern: str) -> BlockRule:
        rule = BlockRule(user_id=user_id, url_pattern=url_pattern)
        self.db.add(rule)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise BlockRuleDuplicate()
        self.db.refresh(rule)
        return rule

    def update(self, rule: BlockRule, **kwargs) -> BlockRule:
        for key, value in kwargs.items():
            setattr(rule, key, value)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise BlockRuleDuplicate()
        self.db.refresh(rule)
        return rule

    def delete(self, rule: BlockRule) -> None:
        self.db.delete(rule)
        self.db.commit()
