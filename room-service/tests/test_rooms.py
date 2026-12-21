import os

os.environ.setdefault("JWT_SECRET_KEY", "1234")
os.environ.setdefault("DATABASE_URL", "mysql+pymysql://placeholder:placeholder@localhost/room_db")
os.environ.setdefault("VIDEO_API_KEY", "test-api-key")
os.environ.setdefault("VIDEO_API_URL", "https://api.daily.co/v1")

from unittest.mock import patch, MagicMock, AsyncMock
import pytest
from datetime import datetime, timezone
from fastapi.testclient import TestClient

from app.main import app
from app.core.security import get_current_user
from app.db.session import get_db
from app.models.room import Room
from app.models.message import Message

NOW = datetime.now(timezone.utc)


def make_room(**kwargs):
    defaults = {
        "room_id": 1,
        "owner_id": 1,
        "name": "테스트 방",
        "is_private": False,
        "is_active": True,
        "participant_count": 0,
        "created_at": NOW,
    }
    defaults.update(kwargs)
    room = MagicMock(spec=Room)
    for k, v in defaults.items():
        setattr(room, k, v)
    return room


def make_message(**kwargs):
    defaults = {
        "message_id": 1,
        "room_id": 1,
        "user_id": 1,
        "content": "안녕하세요",
        "sent_at": NOW,
    }
    defaults.update(kwargs)
    msg = MagicMock(spec=Message)
    for k, v in defaults.items():
        setattr(msg, k, v)
    return msg


app.dependency_overrides[get_current_user] = lambda: 1
app.dependency_overrides[get_db] = lambda: MagicMock()


@pytest.fixture
def client():
    return TestClient(app)


def test_create_room_success(client):
    room = make_room()
    with patch("app.services.room_service.RoomRepository") as MockRepo:
        MockRepo.return_value.create.return_value = room
        res = client.post("/rooms", json={"name": "테스트 방"})
    assert res.status_code == 201
    body = res.json()
    assert body["success"] is True
    assert body["data"]["name"] == "테스트 방"
    assert body["data"]["is_private"] is False


def test_create_private_room_without_password_fail(client):
    res = client.post("/rooms", json={"name": "비공개 방", "is_private": True})
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "ROOM_PASSWORD_REQUIRED"


def test_get_rooms_success(client):
    rooms = [make_room(room_id=1), make_room(room_id=2, name="두번째 방")]
    with patch("app.services.room_service.RoomRepository") as MockRepo:
        MockRepo.return_value.get_all_active.return_value = rooms
        res = client.get("/rooms")
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert len(body["data"]) == 2


def test_get_room_success(client):
    room = make_room()
    with patch("app.services.room_service.RoomRepository") as MockRepo:
        MockRepo.return_value.get_by_id.return_value = room
        res = client.get("/rooms/1")
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert body["data"]["room_id"] == 1


def test_get_room_fail_when_not_found(client):
    with patch("app.services.room_service.RoomRepository") as MockRepo:
        MockRepo.return_value.get_by_id.return_value = None
        res = client.get("/rooms/999")
    assert res.status_code == 404
    body = res.json()
    assert body["success"] is False
    assert body["error"]["code"] == "ROOM_NOT_FOUND"


def test_get_messages_success(client):
    room = make_room()
    messages = [make_message(message_id=1), make_message(message_id=2, content="반갑습니다")]
    with patch("app.services.room_service.RoomRepository") as MockRepo:
        MockRepo.return_value.get_by_id.return_value = room
        MockRepo.return_value.get_messages.return_value = messages
        res = client.get("/rooms/1/messages")
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert len(body["data"]) == 2


def test_join_room_success(client):
    room = make_room()
    with patch("app.services.room_service.RoomRepository") as MockRepo, \
         patch("app.services.room_service.video_client.ensure_room",
               new_callable=AsyncMock, return_value="https://jolgsm.daily.co/jolgsm-room-1"), \
         patch("app.services.room_service.video_client.create_video_token",
               new_callable=AsyncMock, return_value={"token": "test-join-token"}):
        MockRepo.return_value.get_by_id.return_value = room
        MockRepo.return_value.has_valid_invite.return_value = False
        res = client.post("/rooms/1/join")
    assert res.status_code == 201
    body = res.json()
    assert body["success"] is True
    assert body["data"]["join_token"] == "test-join-token"


def test_join_room_returns_room_url_and_uses_ascii_room_name(client):
    """한글 방 이름이어도 Daily 방 이름은 room_id 기반이고, 응답에 room_url 이 포함된다."""
    room = make_room(room_id=7, name="기모찌")
    with patch("app.services.room_service.RoomRepository") as MockRepo, \
         patch("app.services.room_service.video_client.ensure_room",
               new_callable=AsyncMock, return_value="https://jolgsm.daily.co/jolgsm-room-7") as ensure, \
         patch("app.services.room_service.video_client.create_video_token",
               new_callable=AsyncMock, return_value={"token": "t"}) as token:
        MockRepo.return_value.get_by_id.return_value = room
        MockRepo.return_value.has_valid_invite.return_value = False
        res = client.post("/rooms/7/join")
    assert res.status_code == 201
    data = res.json()["data"]
    assert data["room_url"] == "https://jolgsm.daily.co/jolgsm-room-7"
    assert data["join_token"] == "t"
    ensure.assert_awaited_once_with("jolgsm-room-7")
    token.assert_awaited_once_with("jolgsm-room-7", 1)  # (방 이름, user_id)


def test_join_private_room_without_password_fail(client):
    room = make_room(is_private=True, password_hash="$2b$12$hash")
    with patch("app.services.room_service.RoomRepository") as MockRepo:
        MockRepo.return_value.get_by_id.return_value = room
        MockRepo.return_value.has_valid_invite.return_value = False
        res = client.post("/rooms/1/join")
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "ROOM_PASSWORD_REQUIRED"


def test_join_private_room_with_invite_bypass(client):
    room = make_room(is_private=True, password_hash="$2b$12$hash")
    with patch("app.services.room_service.RoomRepository") as MockRepo, \
         patch("app.services.room_service.video_client.ensure_room",
               new_callable=AsyncMock, return_value="https://jolgsm.daily.co/jolgsm-room-1"), \
         patch("app.services.room_service.video_client.create_video_token",
               new_callable=AsyncMock, return_value={"token": "bypass-token"}):
        MockRepo.return_value.get_by_id.return_value = room
        MockRepo.return_value.has_valid_invite.return_value = True
        res = client.post("/rooms/1/join")
    assert res.status_code == 201
    assert res.json()["data"]["join_token"] == "bypass-token"


def test_join_room_fail_when_not_found(client):
    with patch("app.services.room_service.RoomRepository") as MockRepo:
        MockRepo.return_value.get_by_id.return_value = None
        res = client.post("/rooms/999/join")
    assert res.status_code == 404
    body = res.json()
    assert body["success"] is False
    assert body["error"]["code"] == "ROOM_NOT_FOUND"


def test_join_room_when_full_fail(client):
    room = make_room(participant_count=9)
    # 정원 검사는 DB 값이 아니라 웹소켓 매니저의 접속자 수를 기준으로 한다
    with patch("app.services.room_service.RoomRepository") as MockRepo, \
         patch("app.routers.websocket.manager.get_participant_count", return_value=9):
        MockRepo.return_value.get_by_id.return_value = room
        res = client.post("/rooms/1/join")
    assert res.status_code == 409
    assert res.json()["error"]["code"] == "ROOM_FULL"


# ---------------- video_client (Daily.co) ----------------
import asyncio
import httpx
from app.clients import video_client
from app.core.exceptions import RoomVideoUnavailable


def _daily(handler):
    """video_client 가 만드는 httpx.AsyncClient 를 MockTransport 로 바꿔치기한다."""
    real = httpx.AsyncClient

    def factory(*args, **kwargs):
        kwargs["transport"] = httpx.MockTransport(handler)
        return real(*args, **kwargs)

    return patch("app.clients.video_client.httpx.AsyncClient", side_effect=factory)


def test_daily_room_name_is_ascii_and_based_on_room_id():
    assert video_client.daily_room_name(12) == "jolgsm-room-12"


def test_ensure_room_returns_existing_room_without_creating():
    calls = []

    def handler(request):
        calls.append((request.method, request.url.path))
        return httpx.Response(200, json={"url": "https://jolgsm.daily.co/jolgsm-room-1"})

    with _daily(handler):
        url = asyncio.run(video_client.ensure_room("jolgsm-room-1"))
    assert url == "https://jolgsm.daily.co/jolgsm-room-1"
    assert calls == [("GET", "/v1/rooms/jolgsm-room-1")]


def test_ensure_room_creates_private_room_when_missing():
    import json
    posted = {}

    def handler(request):
        if request.method == "GET":
            return httpx.Response(404, json={"error": "not-found"})
        posted.update(json.loads(request.content))
        return httpx.Response(200, json={"url": "https://jolgsm.daily.co/jolgsm-room-2"})

    with _daily(handler):
        url = asyncio.run(video_client.ensure_room("jolgsm-room-2"))
    assert url == "https://jolgsm.daily.co/jolgsm-room-2"
    assert posted["name"] == "jolgsm-room-2"
    assert posted["privacy"] == "private"
    assert posted["properties"]["enable_screenshare"] is True
    assert posted["properties"]["max_participants"] == 9
    assert posted["properties"]["exp"] > 0


def test_ensure_room_falls_back_to_get_when_created_concurrently():
    state = {"gets": 0}

    def handler(request):
        if request.method == "GET":
            state["gets"] += 1
            if state["gets"] == 1:
                return httpx.Response(404, json={})
            return httpx.Response(200, json={"url": "https://jolgsm.daily.co/jolgsm-room-3"})
        return httpx.Response(400, json={"info": "already exists"})

    with _daily(handler):
        url = asyncio.run(video_client.ensure_room("jolgsm-room-3"))
    assert url == "https://jolgsm.daily.co/jolgsm-room-3"


def test_ensure_room_raises_unavailable_on_daily_error():
    with _daily(lambda request: httpx.Response(401, json={"error": "authentication-error"})):
        with pytest.raises(RoomVideoUnavailable):
            asyncio.run(video_client.ensure_room("jolgsm-room-1"))


def test_create_video_token_includes_user_id_and_expiry():
    import json
    sent = {}

    def handler(request):
        sent.update(json.loads(request.content))
        return httpx.Response(200, json={"token": "abc"})

    with _daily(handler):
        result = asyncio.run(video_client.create_video_token("jolgsm-room-1", 4))
    assert result == {"token": "abc"}
    props = sent["properties"]
    assert props["room_name"] == "jolgsm-room-1"
    assert props["user_id"] == "4"  # 프론트가 이 값으로 참가자를 구분한다
    assert props["exp"] > 0
