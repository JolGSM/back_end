from livekit.api import AccessToken, VideoGrants
from app.core.config import settings
from app.core.exceptions import RoomVideoUnavailable


def video_room_name(room_id: int) -> str:
    # 사용자 입력 이름은 중복될 수 있어 서로 다른 방이 통화방을 공유하게 되므로 id 로만 만든다
    return f"jolgsm-{room_id}"


def create_video_token(room_name: str, participant_identity: str) -> dict:
    if not (settings.livekit_url and settings.livekit_api_key and settings.livekit_api_secret):
        raise RoomVideoUnavailable()
    try:
        token = (
            AccessToken(settings.livekit_api_key, settings.livekit_api_secret)
            .with_identity(participant_identity)
            .with_name(participant_identity)
            .with_grants(VideoGrants(room_join=True, room=room_name))
        )
        return {"token": token.to_jwt(), "url": settings.livekit_url}
    except Exception:
        raise RoomVideoUnavailable()
