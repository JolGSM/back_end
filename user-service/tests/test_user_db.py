import os

os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key")
os.environ.setdefault("DATABASE_URL", "sqlite://")

import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from jose import jwt
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.core.exceptions import FriendRequestNotFound
from app.core.security import get_current_user
from app.db.base import Base
from app.models.user import User
from app.models.friend_request import FriendRequest
from app.models.friendship import Friendship
from app.repositories.user_repository import UserRepository
from app.schemas.user import ProfileUpdate
from app.services.user_service import UserService


@pytest.fixture
def db():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(bind=engine)
    s = sessionmaker(bind=engine)()
    s.add_all([User(user_id=1, nickname="a"), User(user_id=2, nickname="b_c"), User(user_id=3, nickname="bxc")])
    s.add(FriendRequest(requester_id=2, target_user_id=1))
    s.commit()
    yield s
    s.close()


def test_accept_twice_is_not_found_and_no_duplicate_friendship(db):
    svc = UserService(db)
    svc.accept_request(1, 1)
    assert db.query(Friendship).count() == 2
    with pytest.raises(FriendRequestNotFound):
        svc.accept_request(1, 1)
    with pytest.raises(FriendRequestNotFound):
        svc.reject_request(1, 1)


def test_search_escapes_like_wildcards(db):
    assert [u.user_id for u in UserRepository(db).search_by_nickname("b_c")] == [2]
    assert UserRepository(db).search_by_nickname("%") == []


def test_create_profile_race_returns_existing(db):
    assert UserRepository(db).create(1, "other").nickname == "a"


@pytest.mark.parametrize("body", [
    {"nickname": ""}, {"nickname": "  "}, {"nickname": "x" * 101},
    {"status_message": "x" * 256}, {"profile_image_url": "javascript:alert(1)"},
])
def test_profile_update_rejects_invalid(body):
    with pytest.raises(ValueError):
        ProfileUpdate(**body)


def test_non_int_user_id_rejected():
    token = jwt.encode({"exp": 4102444800, "user_id": "1"}, settings.jwt_secret_key, algorithm="HS256")
    with pytest.raises(HTTPException) as e:
        get_current_user(HTTPAuthorizationCredentials(scheme="Bearer", credentials=token))
    assert e.value.status_code == 401
