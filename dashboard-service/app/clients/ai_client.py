import httpx
from app.core.config import settings
from app.core.exceptions import DashboardServiceUnavailable


async def get_cv_summary(user_id: int, token: str, start_date: str | None = None,
                         end_date: str | None = None) -> dict:
    params = {k: v for k, v in (("start_date", start_date), ("end_date", end_date)) if v}
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(
                f"{settings.ai_service_url}/ai/cv/users/{user_id}/summary",
                params=params,
                headers={"Authorization": f"Bearer {token}"},
            )
            response.raise_for_status()
            return response.json()["data"]
    except (httpx.HTTPStatusError, httpx.TimeoutException, httpx.RequestError):
        raise DashboardServiceUnavailable("ai")
