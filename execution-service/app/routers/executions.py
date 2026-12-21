from datetime import date as date_cls, datetime
from fastapi import APIRouter, Depends, Query
from app.core.security import get_current_user, get_raw_token
from app.schemas.execution import ExecutionResponse
from app.schemas.common import SuccessResponse
from app.services.execution_service import ExecutionService, KST
from app.clients import calendar_client, session_client

router = APIRouter(prefix="/executions", tags=["Executions"])

@router.get("", response_model=SuccessResponse[ExecutionResponse])
async def get_execution_rate(
    date: date_cls = Query(default=None),
    user_id: int = Depends(get_current_user),
    token: str = Depends(get_raw_token),
):
    if date is None:
        date = datetime.now(KST).date()

    events = await calendar_client.get_events_by_date(str(date), token)
    sessions = await session_client.get_sessions(token)

    service = ExecutionService()
    result = service.calculate_execution_rate(user_id, date, events, sessions)
    return SuccessResponse(data=ExecutionResponse(**result))
