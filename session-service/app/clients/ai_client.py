import httpx
from app.core.config import settings

async def send_detection_event(session_id: int, event_data: dict) -> dict:
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                f"{settings.ai_service_url}/ai/cv/sessions/{session_id}/events",
                json=event_data,
            )
            response.raise_for_status()
            return response.json()
    except (httpx.HTTPStatusError, httpx.TimeoutException, httpx.RequestError):
        return {}

async def request_session_feedback(session_data: dict) -> dict:
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{settings.ai_service_url}/ai/llm/feedback/session",
                json=session_data,
            )
            response.raise_for_status()
            return response.json()
    except (httpx.HTTPStatusError, httpx.TimeoutException, httpx.RequestError):
        return {}
