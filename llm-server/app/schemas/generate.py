from pydantic import BaseModel


class GenerateRequest(BaseModel):
    feedback_type: str  # schedule | session | daily
    context: dict


class GenerateResponse(BaseModel):
    content: dict
