from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.core.security import get_current_user
from app.schemas.block_rule import BlockRuleCreate, BlockRuleUpdate, BlockRuleResponse
from app.schemas.common import SuccessResponse
from app.services.block_service import BlockService

router = APIRouter(prefix="/block-rules", tags=["Block Rules"])

@router.post("", response_model=SuccessResponse[BlockRuleResponse], status_code=201)
def create_rule(
    payload: BlockRuleCreate,
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = BlockService(db)
    result = service.create_rule(user_id, payload)
    return SuccessResponse(data=result)

@router.get("", response_model=SuccessResponse[list[BlockRuleResponse]])
def get_rules(
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = BlockService(db)
    result = service.get_rules(user_id)
    return SuccessResponse(data=result)

@router.patch("/{rule_id}", response_model=SuccessResponse[BlockRuleResponse])
def update_rule(
    rule_id: int,
    payload: BlockRuleUpdate,
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = BlockService(db)
    result = service.update_rule(user_id, rule_id, payload)
    return SuccessResponse(data=result)

@router.delete("/{rule_id}", response_model=SuccessResponse[dict])
def delete_rule(
    rule_id: int,
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = BlockService(db)
    service.delete_rule(user_id, rule_id)
    return SuccessResponse(data={})
