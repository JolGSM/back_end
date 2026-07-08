import httpx
from app.core.config import settings


async def is_friend(friend_user_id: int, token: str) -> bool:
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(
                f"{settings.user_service_url}/users/{friend_user_id}",
                headers={"Authorization": f"Bearer {token}"},
            )
            if resp.status_code == 200:
                return resp.json().get("data", {}).get("is_friend", False)
    except (httpx.TimeoutException, httpx.RequestError):
        pass
    return False
