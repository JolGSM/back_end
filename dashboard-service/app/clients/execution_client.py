import httpx
from app.core.config import settings
from app.core.exceptions import DashboardServiceUnavailable


async def get_execution_rate(target_date: str, token: str) -> dict:
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(
                f"{settings.execution_service_url}/executions",
                params={"target_date": target_date},
                headers={"Authorization": f"Bearer {token}"},
            )
            response.raise_for_status()
            return response.json()["data"]
    except (httpx.HTTPStatusError, httpx.TimeoutException, httpx.RequestError):
        raise DashboardServiceUnavailable("execution")
