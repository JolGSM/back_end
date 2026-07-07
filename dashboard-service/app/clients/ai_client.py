import httpx
from app.core.config import settings
from app.core.exceptions import DashboardServiceUnavailable


async def get_cv_summary(user_id: int, token: str) -> dict:
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(
                f"{settings.ai_service_url}/ai/cv/users/{user_id}/summary",
                headers={"Authorization": f"Bearer {token}"},
            )
            response.raise_for_status()
            return response.json()["data"]
    except (httpx.HTTPStatusError, httpx.TimeoutException, httpx.RequestError):
        raise DashboardServiceUnavailable("ai")
