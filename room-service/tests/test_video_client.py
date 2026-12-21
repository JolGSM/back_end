import os

os.environ.setdefault("JWT_SECRET_KEY", "1234")
os.environ.setdefault("DATABASE_URL", "mysql+pymysql://placeholder:placeholder@localhost/room_db")
os.environ.setdefault("VIDEO_API_KEY", "test-api-key")

import asyncio
import httpx
import pytest
from unittest.mock import patch

from app.clients import video_client
from app.core.exceptions import RoomVideoUnavailable


class FakeResponse:
    def __init__(self, status, data=None):
        self.status_code, self._data = status, data or {}

    def json(self):
        return self._data

    def raise_for_status(self):
        if self.status_code >= 400:
            raise httpx.HTTPStatusError("err", request=None, response=self)


def fake_client(responses, calls):
    class Client:
        def __init__(self, *a, **k): ...
        async def __aenter__(self): return self
        async def __aexit__(self, *a): ...
        async def post(self, url, **kw):
            calls.append(("POST", url, kw.get("json")))
            return responses.pop(0)
        async def get(self, url, **kw):
            calls.append(("GET", url, None))
            return responses.pop(0)
    return Client


def test_video_room_name_sanitizes_invalid_names():
    # 이름이 같은 서로 다른 방이 통화방을 공유하면 안 된다
    assert video_client.video_room_name(7, "study") == "jolgsm-7"
    assert video_client.video_room_name(8, "study") == "jolgsm-8"
    assert video_client.video_room_name(7, "스터디룸") == "jolgsm-7"


def test_creates_private_room_then_token_with_user_info():
    calls = []
    responses = [FakeResponse(200, {"url": "https://x.daily.co/jolgsm-3"}), FakeResponse(200, {"token": "tok"})]
    with patch("app.clients.video_client.httpx.AsyncClient", fake_client(responses, calls)):
        result = asyncio.run(video_client.create_video_token(3, "한글방", user_id=5, is_owner=True))
    assert result == {"token": "tok", "room_url": "https://x.daily.co/jolgsm-3"}
    room_body, token_body = calls[0][2], calls[1][2]["properties"]
    assert room_body["name"] == "jolgsm-3" and room_body["privacy"] == "private"
    assert token_body["room_name"] == "jolgsm-3" and token_body["user_id"] == "5"
    assert token_body["is_owner"] is True and token_body["exp"] > 0


def test_existing_room_is_reused():
    calls = []
    responses = [FakeResponse(400), FakeResponse(200, {"url": "u"}), FakeResponse(200, {"token": "t"})]
    with patch("app.clients.video_client.httpx.AsyncClient", fake_client(responses, calls)):
        result = asyncio.run(video_client.create_video_token(1, "abc", 1, False))
    assert [c[0] for c in calls] == ["POST", "GET", "POST"] and result["room_url"] == "u"


def test_room_creation_failure_raises_unavailable():
    # 400 이고 조회도 404 면(잘못된 이름 등) 조용히 넘어가지 않고 503 으로 알린다
    responses = [FakeResponse(400), FakeResponse(404)]
    with patch("app.clients.video_client.httpx.AsyncClient", fake_client(responses, [])):
        with pytest.raises(RoomVideoUnavailable):
            asyncio.run(video_client.create_video_token(1, "abc", 1, False))
