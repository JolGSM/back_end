import httpx
from app.core.config import settings

async def get_events_by_date(user_id: int, target_date: str, token: str) -> list[dict]:
    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.get(
            f"{settings.calendar_service_url}/calendar/events",
            params={"date": target_date},
            headers={"Authorization": f"Bearer {token}"}
        )
        response.raise_for_status()
        return response.json()["data"]
