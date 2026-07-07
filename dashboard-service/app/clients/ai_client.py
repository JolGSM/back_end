import httpx
from app.core.config import settings

async def get_cv_summary(user_id: int, token: str) -> dict:
    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.get(
            f"{settings.ai_service_url}/ai/cv/users/{user_id}/summary",
            headers={"Authorization": f"Bearer {token}"}
        )
        response.raise_for_status()
        return response.json()["data"]
