import httpx
from app.core.config import settings

async def get_sessions(user_id: int, token: str) -> list[dict]:
    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.get(
            f"{settings.session_service_url}/sessions",
            headers={"Authorization": f"Bearer {token}"}
        )
        response.raise_for_status()
        return response.json()["data"]
