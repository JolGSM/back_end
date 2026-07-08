import os

os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key")
os.environ.setdefault("DATABASE_URL", "mysql+pymysql://placeholder:placeholder@localhost/test")

from unittest.mock import MagicMock
import pytest
from fastapi.testclient import TestClient
from datetime import datetime, timezone

from app.main import app
from app.core.security import get_current_user, get_jwt_payload
from app.db.session import get_db
from app.models.user import User
from app.models.friend_request import FriendRequest

NOW = datetime.now(timezone.utc)

app.dependency_overrides[get_current_user] = lambda: 1
app.dependency_overrides[get_jwt_payload] = lambda: {"user_id": 1, "nickname": "테스트유저"}
app.dependency_overrides[get_db] = lambda: MagicMock()


def make_user(**kwargs):
    defaults = {
        "user_id": 1, "nickname": "테스트유저",
        "profile_image_url": None, "status_message": None, "created_at": NOW,
    }
    defaults.update(kwargs)
    u = MagicMock(spec=User)
    for k, v in defaults.items():
        setattr(u, k, v)
    return u


def make_request(**kwargs):
    defaults = {
        "request_id": 1, "requester_id": 2, "target_user_id": 1,
        "status": "pending", "created_at": NOW,
    }
    defaults.update(kwargs)
    r = MagicMock(spec=FriendRequest)
    for k, v in defaults.items():
        setattr(r, k, v)
    return r


@pytest.fixture
def client():
    return TestClient(app)


def test_get_my_profile_success(client):
    with __import__("unittest.mock", fromlist=["patch"]).patch(
        "app.services.user_service.UserRepository"
    ) as MockRepo:
        MockRepo.return_value.get_by_id.return_value = make_user()
        res = client.get("/users/me")
    assert res.status_code == 200
    assert res.json()["data"]["nickname"] == "테스트유저"


def test_update_profile_success(client):
    user = make_user()
    with __import__("unittest.mock", fromlist=["patch"]).patch(
        "app.services.user_service.UserRepository"
    ) as MockRepo:
        MockRepo.return_value.get_by_id.return_value = user
        MockRepo.return_value.update.return_value = make_user(nickname="수정됨")
        res = client.patch("/users/me", json={"nickname": "수정됨"})
    assert res.status_code == 200
    assert res.json()["data"]["nickname"] == "수정됨"


def test_search_users_success(client):
    with __import__("unittest.mock", fromlist=["patch"]).patch(
        "app.services.user_service.UserRepository"
    ) as MockRepo:
        MockRepo.return_value.search_by_nickname.return_value = [make_user(user_id=2, nickname="지훈")]
        MockRepo.return_value.is_friend.return_value = False
        res = client.get("/users/search?nickname=지훈")
    assert res.status_code == 200
    assert len(res.json()["data"]) == 1


def test_send_friend_request_success(client):
    req = make_request()
    with __import__("unittest.mock", fromlist=["patch"]).patch(
        "app.services.user_service.UserRepository"
    ) as MockRepo:
        MockRepo.return_value.get_by_id.return_value = make_user(user_id=2)
        MockRepo.return_value.is_friend.return_value = False
        MockRepo.return_value.has_pending_request.return_value = False
        MockRepo.return_value.create_friend_request.return_value = req
        res = client.post("/friends/requests", json={"target_user_id": 2})
    assert res.status_code == 201
    assert res.json()["data"]["request_id"] == 1


def test_send_friend_request_self_fail(client):
    res = client.post("/friends/requests", json={"target_user_id": 1})
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "FRIEND_REQUEST_SELF"


def test_get_friends_success(client):
    with __import__("unittest.mock", fromlist=["patch"]).patch(
        "app.services.user_service.UserRepository"
    ) as MockRepo:
        MockRepo.return_value.get_friends.return_value = [make_user(user_id=2, nickname="지훈")]
        res = client.get("/friends")
    assert res.status_code == 200
    assert len(res.json()["data"]) == 1


def test_accept_request_not_found(client):
    with __import__("unittest.mock", fromlist=["patch"]).patch(
        "app.services.user_service.UserRepository"
    ) as MockRepo:
        MockRepo.return_value.get_friend_request.return_value = None
        res = client.post("/friends/requests/999/accept")
    assert res.status_code == 404
