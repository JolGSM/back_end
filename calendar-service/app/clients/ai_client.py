import httpx
from app.core.config import settings

async def request_schedule_feedback(user_id: int, events: list[dict]) -> dict:
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{settings.ai_service_url}/ai/llm/feedback/schedule",
                json={"user_id": user_id, "events": events},
            )
            response.raise_for_status()
            return response.json()
    except (httpx.HTTPStatusError, httpx.TimeoutException, httpx.RequestError):
        return {}
