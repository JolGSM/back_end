from datetime import date
from fastapi import APIRouter, Depends, Query
from app.core.security import get_current_user
from app.schemas.execution import ExecutionResponse
from app.schemas.common import SuccessResponse

router = APIRouter(prefix="/executions", tags=["Executions"])

@router.get("", response_model=SuccessResponse[ExecutionResponse])
async def get_execution_rate(
    target_date: date = Query(default=None),
    user_id: int = Depends(get_current_user)
):
    from datetime import date as date_cls
    if target_date is None:
        target_date = date_cls.today()
    result = ExecutionResponse(
        user_id=user_id,
        date=target_date,
        planned_count=0,
        completed_count=0,
        execution_rate=0.0
    )
    return SuccessResponse(data=result)
