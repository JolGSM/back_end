import os

os.environ.setdefault("JWT_SECRET_KEY", "1234")
os.environ.setdefault("DATABASE_URL", "mysql+pymysql://placeholder:placeholder@localhost/room_db")
os.environ.setdefault("LIVEKIT_URL", "wss://test.livekit.cloud")
os.environ.setdefault("LIVEKIT_API_KEY", "test-key")
os.environ.setdefault("LIVEKIT_API_SECRET", "test-secret-test-secret-test-secret")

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
         patch("app.services.room_service.video_client.create_video_token",
               return_value={"token": "test-join-token", "url": "wss://t"}):
        MockRepo.return_value.get_by_id.return_value = room
        MockRepo.return_value.has_valid_invite.return_value = False
        res = client.post("/rooms/1/join")
    assert res.status_code == 201
    body = res.json()
    assert body["success"] is True
    assert body["data"]["join_token"] == "test-join-token"


def test_join_room_returns_room_url(client):
    room = make_room(room_id=7, name="기모찌")
    with patch("app.services.room_service.RoomRepository") as MockRepo, \
         patch("app.services.room_service.video_client.create_video_token",
               return_value={"token": "t", "url": "wss://test.livekit.cloud"}) as token:
        MockRepo.return_value.get_by_id.return_value = room
        MockRepo.return_value.has_valid_invite.return_value = False
        res = client.post("/rooms/7/join")
    assert res.status_code == 201
    data = res.json()["data"]
    assert data["livekit_url"] == "wss://test.livekit.cloud"
    assert data["join_token"] == "t"
    assert token.call_args.args == ("jolgsm-7", "1")  # 방 이름은 room_id 기반, identity 는 user_id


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
         patch("app.services.room_service.video_client.create_video_token",
               return_value={"token": "bypass-token", "url": "wss://t"}):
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


def test_join_inactive_room_not_found(client):
    with patch("app.services.room_service.RoomRepository") as MockRepo:
        MockRepo.return_value.get_by_id.return_value = make_room(is_active=False)
        res = client.post("/rooms/1/join")
    assert res.status_code == 404


def test_join_private_room_wrong_password(client):
    room = make_room(is_private=True, owner_id=2, password_hash="$2b$12$hash")
    with patch("app.services.room_service.RoomRepository") as MockRepo, \
         patch("app.services.room_service.pwd_context.verify", return_value=False):
        MockRepo.return_value.get_by_id.return_value = room
        MockRepo.return_value.has_valid_invite.return_value = False
        res = client.post("/rooms/1/join", json={"password": "x"})
    assert res.status_code == 403
    assert res.json()["error"]["code"] == "ROOM_INVALID_PASSWORD"


def test_private_room_messages_forbidden_for_outsider(client):
    room = make_room(room_id=77, is_private=True, owner_id=2)
    with patch("app.services.room_service.RoomRepository") as MockRepo:
        MockRepo.return_value.get_by_id.return_value = room
        MockRepo.return_value.has_valid_invite.return_value = False
        res = client.get("/rooms/77/messages")
    assert res.status_code == 403


def test_create_room_rejects_bad_input(client):
    assert client.post("/rooms", json={"name": ""}).status_code == 422
    assert client.post("/rooms", json={"name": "x" * 101}).status_code == 422


def test_manager_register_capacity_and_cleanup():
    from app.routers.websocket import ConnectionManager, user_connections
    m = ConnectionManager()
    sockets = [object() for _ in range(10)]
    results = [m.register(5, ws, i, "n") for i, ws in enumerate(sockets)]
    assert results == [True] * 9 + [False]
    for ws in sockets[:9]:
        m.disconnect(5, ws)
    assert 5 not in m._rooms and not user_connections


def test_missing_token_returns_401():
    saved = app.dependency_overrides.pop(get_current_user, None)
    try:
        res = TestClient(app).get("/rooms")
    finally:
        if saved:
            app.dependency_overrides[get_current_user] = saved
    assert res.status_code == 401


def test_password_attempts_lock_after_repeated_failures():
    from app.services.room_service import PasswordAttempts, MAX_PASSWORD_FAILURES
    from app.core.exceptions import RoomTooManyAttempts
    a = PasswordAttempts()
    for _ in range(MAX_PASSWORD_FAILURES):
        a.check(1, 10)
        a.fail(1, 10)
    with pytest.raises(RoomTooManyAttempts):
        a.check(1, 10)
    a.check(2, 10)  # 다른 사용자는 영향 없음
    a.check(1, 11)  # 다른 방도 영향 없음
    a.reset(1, 10)
    a.check(1, 10)


def test_password_over_72_bytes_is_rejected_not_truncated():
    import pytest
    from pydantic import ValidationError
    from app.schemas.room import JoinRequest, RoomCreate

    assert JoinRequest(password="가" * 24).password == "가" * 24      # 72바이트
    with pytest.raises(ValidationError):
        JoinRequest(password="가" * 30)                               # 90바이트
    with pytest.raises(ValidationError):
        RoomCreate(name="r", is_private=True, password="가" * 25)    # 75바이트
