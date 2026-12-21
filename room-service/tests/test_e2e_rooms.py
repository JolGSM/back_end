"""Real end-to-end flow tests: router -> service -> repository -> SQLAlchemy -> SQLite.
Only outbound HTTP (video / user-service clients) is mocked."""
import os

os.environ.setdefault("JWT_SECRET_KEY", "1234")
os.environ.setdefault("DATABASE_URL", "mysql+pymysql://placeholder:placeholder@localhost/room_db")
os.environ.setdefault("LIVEKIT_URL", "wss://test.livekit.cloud")
os.environ.setdefault("LIVEKIT_API_KEY", "test-key")
os.environ.setdefault("LIVEKIT_API_SECRET", "test-secret-test-secret-test-secret")

from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock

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
from app.models.room import Room  # noqa: F401
from app.models.message import Message  # noqa: F401
from app.models.room_invite import RoomInvite
from app.routers import websocket as wsmod
from app.clients import video_client, user_client
from app.core.exceptions import RoomVideoUnavailable


def tok(uid, **extra):
    return {"Authorization": "Bearer " + jwt.encode({"exp": 4102444800, "user_id": uid, **extra}, settings.jwt_secret_key, algorithm="HS256")}


def raw_tok(uid, **extra):
    return jwt.encode({"exp": 4102444800, "user_id": uid, **extra}, settings.jwt_secret_key, algorithm="HS256")


@pytest.fixture
def env(monkeypatch):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    Local = sessionmaker(bind=engine, autocommit=False, autoflush=False)

    def _db():
        db = Local()
        try:
            yield db
        finally:
            db.close()

    monkeypatch.setattr(video_client, "create_video_token",
                        lambda *a, **k: {"token": "vt", "url": "wss://x"})
    friends = {"ids": set()}

    async def fake_is_friend(fid, token):
        return fid in friends["ids"]

    monkeypatch.setattr(user_client, "is_friend", fake_is_friend)
    monkeypatch.setattr(wsmod, "GRACE_SECONDS", 0)
    wsmod.manager._rooms.clear()
    wsmod.manager._allowed.clear()
    wsmod.user_connections.clear()

    saved = dict(app.dependency_overrides)
    app.dependency_overrides.clear()
    app.dependency_overrides[get_db] = _db
    yield TestClient(app), Local, friends
    app.dependency_overrides.clear()
    app.dependency_overrides.update(saved)
    wsmod.manager._rooms.clear()
    wsmod.manager._allowed.clear()
    wsmod.user_connections.clear()


def mkroom(c, uid=1, name="r", **kw):
    r = c.post("/rooms", headers=tok(uid), json={"name": name, **kw})
    return r


def fake_ws():
    return MagicMock()


def test_no_token_401(env):
    c, *_ = env
    assert c.get("/rooms").status_code == 401


def test_create_public_and_private(env):
    c, *_ = env
    r = mkroom(c)
    assert r.status_code == 201
    d = r.json()["data"]
    assert d["is_private"] is False and d["owner_id"] == 1 and d["is_active"] is True
    assert "password_hash" not in d

    assert mkroom(c, is_private=True).status_code == 400  # password required
    assert mkroom(c, is_private=True, password="").status_code == 400
    r = mkroom(c, is_private=True, password="pw")
    assert r.status_code == 201 and r.json()["data"]["is_private"] is True
    assert mkroom(c, name="").status_code == 422
    assert mkroom(c, is_private=True, password="x" * 73).status_code == 422

    lst = c.get("/rooms", headers=tok(2)).json()["data"]
    assert len(lst) == 2 and all(i["participant_count"] == 0 for i in lst)
    assert c.get("/rooms/999", headers=tok(1)).status_code == 404
    assert c.get(f"/rooms/{d['room_id']}", headers=tok(2)).status_code == 200


def test_join_public(env):
    c, *_ = env
    rid = mkroom(c).json()["data"]["room_id"]
    r = c.post(f"/rooms/{rid}/join", headers=tok(2))
    assert r.status_code == 201
    assert r.json()["data"] == {"join_token": "vt", "livekit_url": "wss://x"}
    assert c.post("/rooms/999/join", headers=tok(2)).status_code == 404


def test_join_private_password(env):
    c, *_ = env
    rid = mkroom(c, is_private=True, password="secret").json()["data"]["room_id"]
    r = c.post(f"/rooms/{rid}/join", headers=tok(2))
    assert r.status_code == 400 and r.json()["error"]["code"] == "ROOM_PASSWORD_REQUIRED"
    r = c.post(f"/rooms/{rid}/join", headers=tok(2), json={"password": "wrong"})
    assert r.status_code == 403 and r.json()["error"]["code"] == "ROOM_INVALID_PASSWORD"
    r = c.post(f"/rooms/{rid}/join", headers=tok(2), json={"password": "secret"})
    assert r.status_code == 201 and r.json()["data"]["join_token"] == "vt"


def test_join_video_unavailable_503(env, monkeypatch):
    c, *_ = env
    rid = mkroom(c).json()["data"]["room_id"]
    monkeypatch.setattr(video_client, "create_video_token", lambda *a, **k: (_ for _ in ()).throw(RoomVideoUnavailable()))
    assert c.post(f"/rooms/{rid}/join", headers=tok(2)).status_code == 503


def test_capacity_9(env):
    c, *_ = env
    rid = mkroom(c).json()["data"]["room_id"]
    for u in range(100, 109):
        assert wsmod.manager.register(rid, fake_ws(), u, f"n{u}")
    assert wsmod.manager.register(rid, fake_ws(), 200, "x") is False
    r = c.post(f"/rooms/{rid}/join", headers=tok(2))
    assert r.status_code == 409 and r.json()["error"]["code"] == "ROOM_FULL"
    lst = c.get("/rooms", headers=tok(2)).json()["data"]
    assert lst[0]["participant_count"] == 9 and len(lst[0]["participants_preview"]) == 5


def test_messages_access_control(env):
    c, Local, _ = env
    pub = mkroom(c, name="pub").json()["data"]["room_id"]
    priv = mkroom(c, name="priv", is_private=True, password="pw").json()["data"]["room_id"]
    db = Local()
    from app.repositories.room_repository import RoomRepository
    repo = RoomRepository(db)
    repo.save_message(pub, 1, "hello pub")
    repo.save_message(priv, 1, "m1")
    repo.save_message(priv, 1, "m2")
    db.close()

    assert [m["content"] for m in c.get(f"/rooms/{pub}/messages", headers=tok(9)).json()["data"]] == ["hello pub"]
    assert c.get(f"/rooms/{priv}/messages", headers=tok(9)).status_code == 403
    msgs = c.get(f"/rooms/{priv}/messages", headers=tok(1)).json()["data"]  # owner
    assert [m["content"] for m in msgs] == ["m1", "m2"]
    # after passing the password join, access is granted
    c.post(f"/rooms/{priv}/join", headers=tok(9), json={"password": "pw"})
    assert c.get(f"/rooms/{priv}/messages", headers=tok(9)).status_code == 200
    assert c.get("/rooms/999/messages", headers=tok(1)).status_code == 404


def test_invite_flow(env):
    c, Local, friends = env
    rid = mkroom(c, is_private=True, password="pw").json()["data"]["room_id"]
    body = {"friend_user_id": 5}

    # inviter not participating -> 403
    r = c.post(f"/rooms/{rid}/invites", headers=tok(1), json=body)
    assert r.status_code == 403 and r.json()["error"]["code"] == "ROOM_INVITE_NOT_PARTICIPANT"

    wsmod.manager.register(rid, fake_ws(), 1, "owner")
    # not a friend -> 403
    r = c.post(f"/rooms/{rid}/invites", headers=tok(1), json=body)
    assert r.status_code == 403 and r.json()["error"]["code"] == "ROOM_INVITE_NOT_FRIEND"

    friends["ids"].add(5)
    # invitee connected via ws gets a notification
    ws = MagicMock()
    ws.send_json = AsyncMock()
    wsmod.user_connections[5] = [ws]
    r = c.post(f"/rooms/{rid}/invites", headers=tok(1), json=body)
    assert r.status_code == 201
    inv = r.json()["data"]
    assert inv["status"] == "pending" and inv["invitee_id"] == 5 and inv["room_id"] == rid
    ws.send_json.assert_awaited_once()
    assert ws.send_json.await_args.args[0]["type"] == "room:invited"

    got = c.get("/rooms/invites", headers=tok(5)).json()["data"]
    assert len(got) == 1 and got[0]["inviter_nickname"] == "owner" and got[0]["room_id"] == rid
    assert c.get("/rooms/invites", headers=tok(6)).json()["data"] == []

    # invitee joins private room without password; can read messages
    assert c.get(f"/rooms/{rid}/messages", headers=tok(5)).status_code == 200
    assert c.post(f"/rooms/{rid}/join", headers=tok(5)).status_code == 201
    # uninvited still blocked
    assert c.post(f"/rooms/{rid}/join", headers=tok(6)).status_code == 400


def test_expired_invite_ignored(env):
    c, Local, friends = env
    rid = mkroom(c, is_private=True, password="pw").json()["data"]["room_id"]
    db = Local()
    db.add(RoomInvite(room_id=rid, inviter_id=1, invitee_id=5, inviter_nickname="o", room_name="r",
                      expires_at=datetime.now(timezone.utc) - timedelta(minutes=1)))
    db.add(RoomInvite(room_id=rid, inviter_id=1, invitee_id=6, inviter_nickname="o", room_name="r",
                      expires_at=datetime.now(timezone.utc) + timedelta(minutes=30)))
    db.commit()
    db.close()
    assert c.get("/rooms/invites", headers=tok(5)).json()["data"] == []
    assert len(c.get("/rooms/invites", headers=tok(6)).json()["data"]) == 1
    assert c.post(f"/rooms/{rid}/join", headers=tok(5)).status_code == 400
    assert c.post(f"/rooms/{rid}/join", headers=tok(6)).status_code == 201


def test_websocket_private_denied_and_chat_persisted(env):
    c, Local, _ = env
    priv = mkroom(c, name="priv", is_private=True, password="pw").json()["data"]["room_id"]
    from starlette.websockets import WebSocketDisconnect
    # 수락 후 닫아야 브라우저가 1008 코드를 받는다(수락 전에 닫으면 코드 없이 1006 으로 보인다)
    with c.websocket_connect(f"/rooms/{priv}/ws?token={raw_tok(9)}") as denied:
        with pytest.raises(WebSocketDisconnect) as exc:
            denied.receive_json()
    assert exc.value.code == 1008
    with c.websocket_connect(f"/rooms/{priv}/ws?token={raw_tok(1, nickname='own')}") as ws:
        assert ws.receive_json()["type"] == "room:user_joined"
        ws.send_json({"type": "chat:send", "content": "hi"})
        assert ws.receive_json()["content"] == "hi"
    msgs = c.get(f"/rooms/{priv}/messages", headers=tok(1)).json()["data"]
    assert [m["content"] for m in msgs] == ["hi"]


@pytest.mark.xfail(reason="BUG: room/message/invite DateTime(timezone=True) columns return tz-naive datetimes (no UTCDateTime restore) -> clients parse created_at/expires_at as local time", strict=True)
def test_response_datetimes_carry_timezone(env):
    c, *_ = env
    d = mkroom(c).json()["data"]
    got = c.get(f"/rooms/{d['room_id']}", headers=tok(1)).json()["data"]
    assert datetime.fromisoformat(got["created_at"].replace("Z", "+00:00")).tzinfo is not None
