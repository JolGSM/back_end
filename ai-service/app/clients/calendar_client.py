import httpx
from app.core.config import settings
from app.core.exceptions import AiServiceUnavailable


async def get_events_by_date(date_str: str, token: str) -> list[dict]:
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(
                f"{settings.calendar_service_url}/calendar/events",
                params={"date": date_str},
                headers={"Authorization": f"Bearer {token}"},
            )
            response.raise_for_status()
            return response.json().get("data", [])
    except (httpx.HTTPStatusError, httpx.TimeoutException, httpx.RequestError):
        raise AiServiceUnavailable("calendar-service 연결 실패")
