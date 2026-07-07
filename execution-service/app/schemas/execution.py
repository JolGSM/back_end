from datetime import date
from pydantic import BaseModel

class ExecutionResponse(BaseModel):
    user_id: int
    date: date
    planned_count: int
    completed_count: int
    execution_rate: float
