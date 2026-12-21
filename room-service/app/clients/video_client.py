import re
import time
import httpx
from app.core.config import settings
from app.core.exceptions import RoomVideoUnavailable

# Daily 방 이름은 영문/숫자/-/_ 만 허용한다. 그 외(한글 등)는 room_id 기반 이름을 쓴다.
_VALID_NAME = re.compile(r"^[A-Za-z0-9_-]{1,128}$")
TOKEN_TTL_SECONDS = 2 * 3600
MAX_PARTICIPANTS = 9  # websocket manager 의 정원과 동일


def video_room_name(room_id: int, name: str) -> str:
    return name if _VALID_NAME.match(name) else f"jolgsm-{room_id}"


def _headers() -> dict:
    return {"Authorization": f"Bearer {settings.video_api_key}"}


async def ensure_room(client: httpx.AsyncClient, name: str) -> str:
    """Daily 방이 없으면 만든다. 이미 있으면 그대로 쓰고 방 URL 을 돌려준다.

    private 방이라 토큰 없이는 입장할 수 없다(앱의 비밀번호/초대 검사를 URL 로 우회 불가).
    """
    response = await client.post(
        f"{settings.video_api_url}/rooms",
        headers=_headers(),
        json={
            "name": name,
            "privacy": "private",
            "properties": {"max_participants": MAX_PARTICIPANTS},
        },
    )
    if response.status_code == 400:  # 이미 존재하는 방일 수 있으므로 조회로 확인한다
        response = await client.get(f"{settings.video_api_url}/rooms/{name}", headers=_headers())
    response.raise_for_status()
    return response.json().get("url", "")


async def create_video_token(room_id: int, room_name: str, user_id: int, is_owner: bool) -> dict:
    name = video_room_name(room_id, room_name)
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            room_url = await ensure_room(client, name)
            response = await client.post(
                f"{settings.video_api_url}/meeting-tokens",
                headers=_headers(),
                json={"properties": {
                    "room_name": name,
                    "user_id": str(user_id),
                    "is_owner": is_owner,
                    "exp": int(time.time()) + TOKEN_TTL_SECONDS,
                }},
            )
            response.raise_for_status()
            return {**response.json(), "room_url": room_url}
    except (httpx.HTTPStatusError, httpx.TimeoutException, httpx.RequestError, ValueError):
        raise RoomVideoUnavailable()
