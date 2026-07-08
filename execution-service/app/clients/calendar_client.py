import httpx
from app.core.config import settings
from app.core.exceptions import ExecutionServiceUnavailable

async def get_events_by_date(target_date: str, token: str) -> list[dict]:
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(
                f"{settings.calendar_service_url}/calendar/events",
                params={"date": target_date},
                headers={"Authorization": f"Bearer {token}"},
            )
            response.raise_for_status()
            return response.json()["data"]
    except (httpx.HTTPStatusError, httpx.TimeoutException, httpx.RequestError):
        raise ExecutionServiceUnavailable("calendar")
