import os

os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key")
os.environ.setdefault("DATABASE_URL", "mysql+pymysql://placeholder:placeholder@localhost/test")

import time
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient
from jose import jwt
from starlette.websockets import WebSocketDisconnect

from app.core.exceptions import AiServiceUnavailable, CvForbidden, CvSessionNotFound
from app.main import app

client = TestClient(app)


def token(user_id=1, kind="access"):
    return jwt.encode({"user_id": user_id, "type": kind, "exp": int(time.time()) + 300}, "test-secret-key", algorithm="HS256")


def ingest_url(session_id=10):
    return f"/ws/cv/sessions/{session_id}/stream/ingest"


def stream_url(session_id=10, tok=""):
    return f"/ws/cv/sessions/{session_id}/stream?token={tok}"


def assert_rejected(path, code, headers=None):
    with pytest.raises(WebSocketDisconnect) as exc:
        with client.websocket_connect(path, headers=headers or {}) as ws:
            ws.receive_text()
    assert exc.value.code == code


def test_ingest_without_token_is_rejected():
    assert_rejected(ingest_url(), 4001)


def test_subscribe_without_token_is_rejected():
    assert_rejected(stream_url(), 4001)


def test_refresh_token_is_rejected():
    assert_rejected(stream_url(tok=token(kind="refresh")), 4001)


def test_other_users_session_is_rejected_for_subscribe_and_ingest():
    with patch("app.routers.cv_stream.session_client.get_session", AsyncMock(side_effect=CvForbidden())):
        assert_rejected(stream_url(tok=token()), 4003)
        assert_rejected(ingest_url(), 4003, {"Authorization": f"Bearer {token()}"})


def test_missing_session_is_rejected():
    with patch("app.routers.cv_stream.session_client.get_session", AsyncMock(side_effect=CvSessionNotFound())):
        assert_rejected(stream_url(tok=token()), 4003)


def test_session_service_down_is_rejected():
    with patch("app.routers.cv_stream.session_client.get_session", AsyncMock(side_effect=AiServiceUnavailable("x"))):
        assert_rejected(stream_url(tok=token()), 1011)


def test_owner_can_ingest_and_subscriber_receives_frame():
    tok = token()
    with patch("app.routers.cv_stream.session_client.get_session", AsyncMock(return_value={"session_id": 10})):
        with client.websocket_connect(stream_url(tok=tok)) as sub:
            with client.websocket_connect(ingest_url(), headers={"Authorization": f"Bearer {tok}"}) as producer:
                producer.send_json({"session_id": 10, "frame": "abc", "status": "normal", "perclos": 0})
                assert sub.receive_json()["frame"] == "abc"
