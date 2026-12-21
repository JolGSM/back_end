import os

os.environ.setdefault("JWT_SECRET_KEY", "1234")
os.environ.setdefault("DATABASE_URL", "mysql+pymysql://placeholder:placeholder@localhost/room_db")
os.environ.setdefault("LIVEKIT_URL", "wss://test.livekit.cloud")
os.environ.setdefault("LIVEKIT_API_KEY", "test-key")
os.environ.setdefault("LIVEKIT_API_SECRET", "test-secret-test-secret-test-secret")

import pytest
from jose import jwt
from unittest.mock import patch

from app.clients import video_client
from app.core.config import settings
from app.core.exceptions import RoomVideoUnavailable


def test_video_room_name_uses_only_id():
    # 이름이 같은 서로 다른 방이 통화방을 공유하면 안 된다
    assert video_client.video_room_name(7) == "jolgsm-7"
    assert video_client.video_room_name(8) == "jolgsm-8"


def test_token_has_livekit_claims():
    result = video_client.create_video_token("jolgsm-3", "5")
    assert result["url"] == settings.livekit_url
    claims = jwt.decode(result["token"], settings.livekit_api_secret, algorithms=["HS256"], options={"verify_aud": False})
    assert claims["iss"] == settings.livekit_api_key
    assert claims["sub"] == "5"  # 프론트가 참가자를 user_id 로 구분
    assert claims["video"]["room"] == "jolgsm-3" and claims["video"]["roomJoin"] is True


def test_missing_config_raises_unavailable():
    with patch.object(settings, "livekit_api_secret", ""):
        with pytest.raises(RoomVideoUnavailable):
            video_client.create_video_token("jolgsm-1", "1")
