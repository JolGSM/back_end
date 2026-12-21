import os

os.environ.setdefault("DATABASE_URL", "sqlite:///./test.db")
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-for-testing")
os.environ.setdefault("DATAGSM_CLIENT_ID", "test-client-id")
os.environ.setdefault("DATAGSM_CLIENT_SECRET", "test-client-secret")
os.environ.setdefault("DATAGSM_REDIRECT_URI", "http://localhost:3000/callback")

from unittest.mock import patch, AsyncMock
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.db.base import Base
from app.db.session import get_db
from app.core.exceptions import AuthOAuthFailed

SQLITE_URL = "sqlite:///./test.db"
engine = create_engine(SQLITE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client():
    return TestClient(app)


MOCK_USERINFO = {
    "id": 99,
    "email": "test@gsm.hs.kr",
    "isStudent": True,
    "student": {"name": "홍길동"},
}


MOCK_CODE_VERIFIER = "test-code-verifier-value-that-is-long-enough-for-pkce"


def test_get_oauth_url(client):
    from urllib.parse import unquote
    res = client.get("/auth/oauth/url")
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    data = body["data"]
    assert "code_verifier" in data
    url = unquote(data["url"])
    assert "test-client-id" in url
    assert "http://localhost:3000/callback" in url
    assert "response_type=code" in url
    assert "code_challenge=" in url
    assert "code_challenge_method=S256" in url


def test_oauth_callback_signup(client):
    with patch("app.clients.datagsm_client.exchange_code", new_callable=AsyncMock, return_value="datagsm-token"), \
         patch("app.clients.datagsm_client.get_userinfo", new_callable=AsyncMock, return_value=MOCK_USERINFO):
        res = client.post("/auth/oauth/callback", json={"code": "auth-code", "code_verifier": MOCK_CODE_VERIFIER})
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert "access_token" in body["data"]
    assert "refresh_token" in body["data"]


def test_oauth_callback_login_existing_user(client):
    with patch("app.clients.datagsm_client.exchange_code", new_callable=AsyncMock, return_value="datagsm-token"), \
         patch("app.clients.datagsm_client.get_userinfo", new_callable=AsyncMock, return_value=MOCK_USERINFO):
        client.post("/auth/oauth/callback", json={"code": "auth-code", "code_verifier": MOCK_CODE_VERIFIER})
        res = client.post("/auth/oauth/callback", json={"code": "auth-code", "code_verifier": MOCK_CODE_VERIFIER})
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert "access_token" in body["data"]


def test_oauth_callback_not_gsm_student(client):
    non_student_info = {**MOCK_USERINFO, "isStudent": False, "student": None}
    with patch("app.clients.datagsm_client.exchange_code", new_callable=AsyncMock, return_value="datagsm-token"), \
         patch("app.clients.datagsm_client.get_userinfo", new_callable=AsyncMock, return_value=non_student_info):
        res = client.post("/auth/oauth/callback", json={"code": "auth-code", "code_verifier": MOCK_CODE_VERIFIER})
    assert res.status_code == 403
    body = res.json()
    assert body["success"] is False
    assert body["error"]["code"] == "AUTH_NOT_GSM_STUDENT"


def test_oauth_callback_exchange_fail(client):
    with patch("app.clients.datagsm_client.exchange_code", new_callable=AsyncMock, side_effect=AuthOAuthFailed()):
        res = client.post("/auth/oauth/callback", json={"code": "bad-code", "code_verifier": MOCK_CODE_VERIFIER})
    assert res.status_code == 401
    body = res.json()
    assert body["success"] is False
    assert body["error"]["code"] == "AUTH_OAUTH_FAILED"


def _login(client):
    with patch("app.clients.datagsm_client.exchange_code", new_callable=AsyncMock, return_value="t"), \
         patch("app.clients.datagsm_client.get_userinfo", new_callable=AsyncMock, return_value=MOCK_USERINFO):
        return client.post("/auth/oauth/callback", json={"code": "c", "code_verifier": MOCK_CODE_VERIFIER}).json()["data"]


def test_refresh_rejects_access_token(client):
    tokens = _login(client)
    res = client.post("/auth/refresh", json={"refresh_token": tokens["access_token"]})
    assert res.status_code == 401


def test_logout_rejects_refresh_token(client):
    tokens = _login(client)
    assert client.post("/auth/logout", headers={"Authorization": f"Bearer {tokens['refresh_token']}"}).status_code == 401
    assert client.post("/auth/logout", headers={"Authorization": f"Bearer {tokens['access_token']}"}).status_code == 200


def test_refresh_rejects_token_without_exp(client):
    from jose import jwt
    _login(client)
    tok = jwt.encode({"user_id": 1, "type": "refresh"}, "test-secret-key-for-testing", algorithm="HS256")
    assert client.post("/auth/refresh", json={"refresh_token": tok}).status_code == 401


def test_refresh_rejects_unknown_user(client):
    from datetime import datetime, timedelta, timezone
    from jose import jwt
    tok = jwt.encode({"user_id": 999, "exp": datetime.now(timezone.utc) + timedelta(days=1)},
                     "test-secret-key-for-testing", algorithm="HS256")
    assert client.post("/auth/refresh", json={"refresh_token": tok}).status_code == 401


def test_oauth_callback_malformed_userinfo(client):
    bad = {"id": 1, "email": "a@b.c", "isStudent": True, "student": None}
    with patch("app.clients.datagsm_client.exchange_code", new_callable=AsyncMock, return_value="t"), \
         patch("app.clients.datagsm_client.get_userinfo", new_callable=AsyncMock, return_value=bad):
        res = client.post("/auth/oauth/callback", json={"code": "c", "code_verifier": MOCK_CODE_VERIFIER})
    assert res.status_code == 401


def test_refresh_success(client):
    from datetime import datetime, timedelta, timezone
    from jose import jwt

    _login(client)

    refresh_token = jwt.encode(
        {"user_id": 1, "exp": datetime.now(timezone.utc) + timedelta(days=7)},
        "test-secret-key-for-testing",
        algorithm="HS256",
    )
    res = client.post("/auth/refresh", json={"refresh_token": refresh_token})
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert "access_token" in body["data"]
    assert "refresh_token" in body["data"]


def _decode(token):
    from jose import jwt
    return jwt.decode(token, "test-secret-key-for-testing", algorithms=["HS256"])


def test_refresh_keeps_nickname_from_refresh_token(client):
    from datetime import datetime, timedelta, timezone
    from jose import jwt

    refresh_token = jwt.encode(
        {"user_id": 1, "nickname": "조영재", "exp": datetime.now(timezone.utc) + timedelta(days=7)},
        "test-secret-key-for-testing",
        algorithm="HS256",
    )
    res = client.post("/auth/refresh", json={"refresh_token": refresh_token})
    assert res.status_code == 200
    data = res.json()["data"]
    assert _decode(data["access_token"])["nickname"] == "조영재"
    # 다음 갱신에서도 이름이 유지되어야 한다
    assert _decode(data["refresh_token"])["nickname"] == "조영재"


def test_refresh_fills_nickname_from_db_for_old_token(client):
    """닉네임이 없는 예전 refresh token 도 DB 의 닉네임으로 보충한다."""
    from datetime import datetime, timedelta, timezone
    from jose import jwt
    from app.repositories.user_repository import UserRepository

    db = TestingSessionLocal()
    try:
        user = UserRepository(db).create(datagsm_id=777, email="a@gsm.hs.kr", nickname="윤덕영")
        user_id = user.user_id
    finally:
        db.close()

    old_token = jwt.encode(
        {"user_id": user_id, "exp": datetime.now(timezone.utc) + timedelta(days=7)},
        "test-secret-key-for-testing",
        algorithm="HS256",
    )
    res = client.post("/auth/refresh", json={"refresh_token": old_token})
    assert res.status_code == 200
    data = res.json()["data"]
    assert _decode(data["access_token"])["nickname"] == "윤덕영"
    assert _decode(data["refresh_token"])["nickname"] == "윤덕영"


def test_refresh_fail_when_token_invalid(client):
    res = client.post("/auth/refresh", json={"refresh_token": "invalid.token.value"})
    assert res.status_code == 401
    body = res.json()
    assert body["success"] is False
    assert body["error"]["code"] == "AUTH_TOKEN_INVALID"
