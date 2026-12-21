"""Real end-to-end flow tests: router -> service -> repository -> SQLAlchemy -> SQLite."""
import os

os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key")
os.environ.setdefault("DATABASE_URL", "sqlite://")

import pytest
from fastapi.testclient import TestClient
from jose import jwt
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.user import User  # noqa: F401
from app.models.friend_request import FriendRequest  # noqa: F401
from app.models.friendship import Friendship  # noqa: F401


def tok(uid, nick=None, **extra):
    p = {"user_id": uid, **extra}
    if nick:
        p["nickname"] = nick
    return {"Authorization": "Bearer " + jwt.encode({"exp": 4102444800, **p}, settings.jwt_secret_key, algorithm="HS256")}


@pytest.fixture
def c():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    Local = sessionmaker(bind=engine, autocommit=False, autoflush=False)

    def _db():
        db = Local()
        try:
            yield db
        finally:
            db.close()

    saved = dict(app.dependency_overrides)
    app.dependency_overrides.clear()
    app.dependency_overrides[get_db] = _db
    yield TestClient(app)
    app.dependency_overrides.clear()
    app.dependency_overrides.update(saved)


def register(c, uid, nick=None):
    r = c.get("/users/me", headers=tok(uid, nick or f"nick{uid}"))
    assert r.status_code == 200
    return r.json()["data"]


def test_auth(c):
    assert c.get("/users/me").status_code == 401
    assert c.get("/users/me", headers=tok(1, type="refresh")).status_code == 401


def test_profile_created_on_first_read_and_idempotent(c):
    d = register(c, 1, "alice")
    assert d["user_id"] == 1 and d["nickname"] == "alice" and d["profile_image_url"] is None
    # second read with a different token nickname must not overwrite
    d2 = c.get("/users/me", headers=tok(1, "other")).json()["data"]
    assert d2["nickname"] == "alice"
    # default nickname when claim missing
    assert c.get("/users/me", headers=tok(7)).json()["data"]["nickname"] == "user_7"
    # long nickname claim truncated to column size
    assert len(c.get("/users/me", headers=tok(8, "n" * 300)).json()["data"]["nickname"]) == 100


def test_profile_update_and_validation(c):
    register(c, 1, "alice")
    h = tok(1)
    r = c.patch("/users/me", headers=h, json={"nickname": "bob", "status_message": "hi",
                                              "profile_image_url": "https://x/y.png"})
    assert r.status_code == 200 and r.json()["data"]["nickname"] == "bob"
    got = c.get("/users/me", headers=h).json()["data"]
    assert got["status_message"] == "hi" and got["profile_image_url"] == "https://x/y.png"
    # partial update leaves others
    c.patch("/users/me", headers=h, json={"status_message": "yo"})
    got = c.get("/users/me", headers=h).json()["data"]
    assert got["nickname"] == "bob" and got["status_message"] == "yo"

    for bad in ({"nickname": ""}, {"nickname": "   "}, {"nickname": "x" * 101},
                {"profile_image_url": "javascript:alert(1)"}, {"profile_image_url": "data:text/html,x"},
                {"status_message": "s" * 256}):
        assert c.patch("/users/me", headers=h, json=bad).status_code == 422, bad
    assert c.get("/users/me", headers=h).json()["data"]["nickname"] == "bob"


def test_patch_before_first_read_is_404(c):
    # documents current behaviour: profile must exist (created by GET /users/me) first
    assert c.patch("/users/me", headers=tok(1), json={"nickname": "z"}).status_code == 404


def test_other_profile(c):
    register(c, 1)
    register(c, 2)
    r = c.get("/users/2", headers=tok(1))
    assert r.status_code == 200 and r.json()["data"]["is_friend"] is False
    assert c.get("/users/99", headers=tok(1)).status_code == 404


def test_friend_flow(c):
    register(c, 1, "a")
    register(c, 2, "b")
    h1, h2 = tok(1), tok(2)

    assert c.post("/friends/requests", headers=h1, json={"target_user_id": 1}).status_code == 400
    assert c.post("/friends/requests", headers=h1, json={"target_user_id": 99}).status_code == 404

    r = c.post("/friends/requests", headers=h1, json={"target_user_id": 2})
    assert r.status_code == 201 and r.json()["data"]["status"] == "pending"
    rid = r.json()["data"]["request_id"]

    # duplicates in both directions
    assert c.post("/friends/requests", headers=h1, json={"target_user_id": 2}).status_code == 409
    assert c.post("/friends/requests", headers=h2, json={"target_user_id": 1}).status_code == 409

    got = c.get("/friends/requests", headers=h2).json()["data"]
    assert len(got) == 1 and got[0]["requester_nickname"] == "a"
    assert c.get("/friends/requests", headers=h1).json()["data"] == []

    # requester can't accept own request; stranger can't either
    assert c.post(f"/friends/requests/{rid}/accept", headers=h1).status_code == 404
    register(c, 3)
    assert c.post(f"/friends/requests/{rid}/accept", headers=tok(3)).status_code == 404

    assert c.post(f"/friends/requests/{rid}/accept", headers=h2).status_code == 200
    # duplicate accept / reject after accept
    assert c.post(f"/friends/requests/{rid}/accept", headers=h2).status_code == 404
    assert c.post(f"/friends/requests/{rid}/reject", headers=h2).status_code == 404

    # bidirectional friendship
    assert [f["user_id"] for f in c.get("/friends", headers=h1).json()["data"]] == [2]
    assert [f["user_id"] for f in c.get("/friends", headers=h2).json()["data"]] == [1]
    assert c.get("/users/2", headers=h1).json()["data"]["is_friend"] is True
    assert c.get("/users/1", headers=h2).json()["data"]["is_friend"] is True
    assert c.post("/friends/requests", headers=h1, json={"target_user_id": 2}).status_code == 409
    assert c.get("/friends/requests", headers=h2).json()["data"] == []

    # delete friend, both directions gone, then 404
    assert c.delete("/friends/2", headers=h1).status_code == 200
    assert c.get("/friends", headers=h2).json()["data"] == []
    assert c.delete("/friends/2", headers=h1).status_code == 404


def test_reject_flow_then_resend(c):
    register(c, 1)
    register(c, 2)
    rid = c.post("/friends/requests", headers=tok(1), json={"target_user_id": 2}).json()["data"]["request_id"]
    assert c.post(f"/friends/requests/{rid}/reject", headers=tok(2)).status_code == 200
    assert c.post(f"/friends/requests/{rid}/reject", headers=tok(2)).status_code == 404
    assert c.post(f"/friends/requests/{rid}/accept", headers=tok(2)).status_code == 404
    assert c.get("/friends", headers=tok(1)).json()["data"] == []
    assert c.post("/friends/requests", headers=tok(1), json={"target_user_id": 2}).status_code == 201
    assert c.post("/friends/requests/999/accept", headers=tok(2)).status_code == 404


def test_search_escaping_and_self_exclusion(c):
    for uid, nick in [(1, "me_user"), (2, "100%real"), (3, "abc"), (4, "a_c"), (5, "back/slash"), (6, "ABCdef")]:
        register(c, uid, nick)
    h = tok(1)

    def s(q):
        r = c.get("/users/search", headers=h, params={"nickname": q})
        assert r.status_code == 200
        return sorted(u["nickname"] for u in r.json()["data"])

    assert s("%") == ["100%real"]
    assert s("_") == ["a_c"]  # me_user (self) excluded; abc has no underscore
    assert s("a_c") == ["a_c"]  # '_' must not behave as single-char wildcard
    assert s("/") == ["back/slash"]
    assert s("abc") == ["ABCdef", "abc"] or s("abc") == ["abc"]  # case-insensitivity depends on DB collation
    assert s("zzz") == []
    assert c.get("/users/search", headers=h, params={"nickname": ""}).status_code == 422
    assert c.get("/users/search", headers=h).status_code == 422


def test_search_is_friend_flag(c):
    register(c, 1, "x")
    register(c, 2, "target")
    rid = c.post("/friends/requests", headers=tok(1), json={"target_user_id": 2}).json()["data"]["request_id"]
    c.post(f"/friends/requests/{rid}/accept", headers=tok(2))
    r = c.get("/users/search", headers=tok(1), params={"nickname": "targ"}).json()["data"]
    assert r[0]["is_friend"] is True
