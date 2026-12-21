"""LiveKit 입장 토큰 발급.

LiveKit 은 방을 미리 만들 필요가 없다(처음 접속할 때 자동 생성). 서버는 API Key/Secret 으로
서명한 JWT 를 발급하기만 하면 되고, 외부 API 호출이 없다.
방 이름은 id 로만 만든다 — 사용자 입력 이름은 중복될 수 있어 서로 다른 방이 통화방을 공유하게 된다.
"""
import time

from jose import jwt

from app.core.config import settings
from app.core.exceptions import RoomVideoUnavailable

TOKEN_TTL_SECONDS = 6 * 3600


def video_room_name(room_id: int, name: str) -> str:
    return f"jolgsm-{room_id}"


async def create_video_token(room_id: int, room_name: str, user_id: int, is_owner: bool) -> dict:
    """{"token": LiveKit JWT, "room_url": LiveKit 서버 wss 주소} 를 돌려준다."""
    if not (settings.livekit_url and settings.livekit_api_key and settings.livekit_api_secret):
        raise RoomVideoUnavailable()
    now = int(time.time())
    claims = {
        "iss": settings.livekit_api_key,
        "sub": str(user_id),  # 프론트가 참가자를 user_id 로 구분한다
        "nbf": now - 10,
        "exp": now + TOKEN_TTL_SECONDS,
        "video": {
            "room": video_room_name(room_id, room_name),
            "roomJoin": True,
            "canPublish": True,
            "canSubscribe": True,
            "canPublishData": True,
            "roomAdmin": bool(is_owner),
        },
    }
    try:
        token = jwt.encode(claims, settings.livekit_api_secret, algorithm="HS256")
    except Exception:
        raise RoomVideoUnavailable()
    return {"token": token, "room_url": settings.livekit_url}
