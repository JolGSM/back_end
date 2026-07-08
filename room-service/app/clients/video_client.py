import httpx
from app.core.config import settings
from app.core.exceptions import RoomVideoUnavailable

async def create_video_token(room_name: str) -> dict:
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                f"{settings.video_api_url}/meeting-tokens",
                headers={"Authorization": f"Bearer {settings.video_api_key}"},
                json={"properties": {"room_name": room_name}},
            )
            response.raise_for_status()
            return response.json()
    except (httpx.HTTPStatusError, httpx.TimeoutException, httpx.RequestError):
        raise RoomVideoUnavailable()
