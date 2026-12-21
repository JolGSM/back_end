import time
import httpx
from app.core.config import settings
from app.core.exceptions import RoomVideoUnavailable

# Daily 방은 자동 만료되도록 둔다. 이 시간이 지나도 입장할 때마다 ensure_room 이 다시 만든다.
ROOM_LIFETIME_SECONDS = 24 * 60 * 60
TOKEN_LIFETIME_SECONDS = 6 * 60 * 60
MAX_PARTICIPANTS = 9

_HTTP_ERRORS = (httpx.HTTPStatusError, httpx.TimeoutException, httpx.RequestError, KeyError, ValueError)


def daily_room_name(room_id: int) -> str:
    """Daily 방 이름은 영문/숫자/-/_ 만 가능해서 한글 방 이름 대신 room_id 로 만든다."""
    return f"jolgsm-room-{room_id}"


def _headers() -> dict:
    return {"Authorization": f"Bearer {settings.video_api_key}"}


async def ensure_room(room_name: str) -> str:
    """Daily 방이 없으면 만들고, 접속 주소(room_url)를 돌려준다."""
    base = settings.video_api_url
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(f"{base}/rooms/{room_name}", headers=_headers())
            if response.status_code == 200:
                return response.json()["url"]
            if response.status_code != 404:
                response.raise_for_status()

            response = await client.post(
                f"{base}/rooms",
                headers=_headers(),
                json={
                    "name": room_name,
                    "privacy": "private",  # 토큰이 있어야 입장 (방 입장 API 를 통과한 사람만)
                    "properties": {
                        "exp": int(time.time()) + ROOM_LIFETIME_SECONDS,
                        "eject_at_room_exp": True,
                        "max_participants": MAX_PARTICIPANTS,
                        "enable_screenshare": True,
                    },
                },
            )
            if response.status_code == 400:
                # 동시에 입장한 다른 사람이 먼저 만들었을 수 있다
                response = await client.get(f"{base}/rooms/{room_name}", headers=_headers())
            response.raise_for_status()
            return response.json()["url"]
    except _HTTP_ERRORS:
        raise RoomVideoUnavailable()


async def create_video_token(room_name: str, user_id: int | None = None) -> dict:
    properties = {
        "room_name": room_name,
        "exp": int(time.time()) + TOKEN_LIFETIME_SECONDS,
    }
    if user_id is not None:
        # 프론트(useDailyCall)가 Daily 참가자의 user_id 로 영상을 사용자에게 연결한다
        properties["user_id"] = str(user_id)
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                f"{settings.video_api_url}/meeting-tokens",
                headers=_headers(),
                json={"properties": properties},
            )
            response.raise_for_status()
            return response.json()
    except _HTTP_ERRORS:
        raise RoomVideoUnavailable()
