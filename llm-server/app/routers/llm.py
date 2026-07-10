from fastapi import APIRouter, Depends
from app.core.security import get_current_user
from app.schemas.common import SuccessResponse
from app.schemas.llm_feedback import GenerateRequest, GenerateResponse
from app.services import llm_service

router = APIRouter()


@router.post("/llm/generate", response_model=SuccessResponse[GenerateResponse])
async def generate(
    payload: GenerateRequest,
    user_id: int = Depends(get_current_user),
):
    content = await llm_service.generate(payload.feedback_type, payload.context)
    return SuccessResponse(data=GenerateResponse(content=content))
