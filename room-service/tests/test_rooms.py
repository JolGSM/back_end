import os

# 테스트용 가짜 환경변수 — 실제 서버/DB 없이 테스트하기 위해 미리 설정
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
    # 테스트용 가짜 Room 객체 생성 — 실제 DB 없이 동작하도록 MagicMock 사용
    defaults = {
        "room_id": 1,
        "owner_id": 1,
        "name": "테스트 방",
        "is_active": True,
        "created_at": NOW,
    }
    defaults.update(kwargs)
    room = MagicMock(spec=Room)
    for k, v in defaults.items():
        setattr(room, k, v)
    return room


def make_message(**kwargs):
    # 테스트용 가짜 Message 객체 생성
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


# 모든 테스트에서 로그인 검사를 건너뜀 (user_id=1로 고정)
app.dependency_overrides[get_current_user] = lambda: 1
# 모든 테스트에서 DB 연결을 가짜 객체로 대체
app.dependency_overrides[get_db] = lambda: MagicMock()


@pytest.fixture
def client():
    # 테스트용 HTTP 클라이언트 — 실제 서버 실행 없이 API 호출 가능
    return TestClient(app)


def test_create_room_success(client):
    # 방 생성 성공 테스트
    # RoomRepository.create가 가짜 room 객체를 반환하도록 mock 처리
    room = make_room()
    with patch("app.services.room_service.RoomRepository") as MockRepo:
        MockRepo.return_value.create.return_value = room
        res = client.post("/rooms", json={"name": "테스트 방"})
    assert res.status_code == 201
    body = res.json()
    assert body["success"] is True
    assert body["data"]["name"] == "테스트 방"


def test_get_rooms_success(client):
    # 전체 방 목록 조회 성공 테스트
    rooms = [make_room(room_id=1), make_room(room_id=2, name="두번째 방")]
    with patch("app.services.room_service.RoomRepository") as MockRepo:
        MockRepo.return_value.get_all_active.return_value = rooms
        res = client.get("/rooms")
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert len(body["data"]) == 2


def test_get_room_success(client):
    # 방 단건 조회 성공 테스트
    room = make_room()
    with patch("app.services.room_service.RoomRepository") as MockRepo:
        MockRepo.return_value.get_by_id.return_value = room
        res = client.get("/rooms/1")
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert body["data"]["room_id"] == 1


def test_get_room_fail_when_not_found(client):
    # 존재하지 않는 방 조회 → 404 응답 확인
    with patch("app.services.room_service.RoomRepository") as MockRepo:
        MockRepo.return_value.get_by_id.return_value = None
        res = client.get("/rooms/999")
    assert res.status_code == 404
    body = res.json()
    assert body["success"] is False
    assert body["error"]["code"] == "ROOM_NOT_FOUND"


def test_get_messages_success(client):
    # 채팅 내역 조회 성공 테스트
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
    # 방 참가 성공 테스트
    # video_client.create_video_token은 외부 API 호출이라 AsyncMock으로 대체
    room = make_room()
    with patch("app.services.room_service.RoomRepository") as MockRepo, \
         patch("app.services.room_service.video_client.create_video_token",
               new_callable=AsyncMock, return_value={"token": "test-join-token"}):
        MockRepo.return_value.get_by_id.return_value = room
        res = client.post("/rooms/1/join")
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert body["data"]["join_token"] == "test-join-token"


def test_join_room_fail_when_not_found(client):
    # 존재하지 않는 방 참가 시도 → 404 응답 확인
    with patch("app.services.room_service.RoomRepository") as MockRepo:
        MockRepo.return_value.get_by_id.return_value = None
        res = client.post("/rooms/999/join")
    assert res.status_code == 404
    body = res.json()
    assert body["success"] is False
    assert body["error"]["code"] == "ROOM_NOT_FOUND"
