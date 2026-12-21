from livekit.api import AccessToken, VideoGrants
from app.core.config import settings
from app.core.exceptions import RoomVideoUnavailable


def create_video_token(room_name: str, participant_identity: str) -> dict:
    if not settings.livekit_api_key or not settings.livekit_api_secret:
        raise RoomVideoUnavailable()
    try:
        token = (
            AccessToken(settings.livekit_api_key, settings.livekit_api_secret)
            .with_identity(participant_identity)
            .with_name(participant_identity)
            .add_grant(VideoGrants(room_join=True, room=room_name))
        )
        return {"token": token.to_jwt(), "url": settings.livekit_url}
    except Exception:
        raise RoomVideoUnavailable()
