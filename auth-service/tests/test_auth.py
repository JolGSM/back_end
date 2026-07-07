import os

os.environ.setdefault("DATABASE_URL", "sqlite:///./test.db")
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-for-testing")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.db.base import Base
from app.db.session import get_db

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


SIGNUP_PAYLOAD = {
    "email": "test@example.com",
    "password": "password123",
    "nickname": "테스터",
}


def test_signup_success(client):
    res = client.post("/auth/signup", json=SIGNUP_PAYLOAD)
    assert res.status_code == 201
    body = res.json()
    assert body["success"] is True
    assert body["data"]["email"] == SIGNUP_PAYLOAD["email"]
    assert body["data"]["nickname"] == SIGNUP_PAYLOAD["nickname"]
    assert "user_id" in body["data"]


def test_signup_fail_when_email_duplicated(client):
    client.post("/auth/signup", json=SIGNUP_PAYLOAD)
    res = client.post("/auth/signup", json=SIGNUP_PAYLOAD)
    assert res.status_code == 409
    body = res.json()
    assert body["success"] is False
    assert body["error"]["code"] == "AUTH_EMAIL_DUPLICATED"


def test_login_success(client):
    client.post("/auth/signup", json=SIGNUP_PAYLOAD)
    res = client.post(
        "/auth/login",
        json={"email": SIGNUP_PAYLOAD["email"], "password": SIGNUP_PAYLOAD["password"]},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert "access_token" in body["data"]
    assert "refresh_token" in body["data"]


def test_login_fail_when_invalid_credentials(client):
    client.post("/auth/signup", json=SIGNUP_PAYLOAD)
    res = client.post(
        "/auth/login",
        json={"email": SIGNUP_PAYLOAD["email"], "password": "wrong-password"},
    )
    assert res.status_code == 401
    body = res.json()
    assert body["success"] is False
    assert body["error"]["code"] == "AUTH_INVALID_CREDENTIALS"


def test_refresh_success(client):
    client.post("/auth/signup", json=SIGNUP_PAYLOAD)
    login_res = client.post(
        "/auth/login",
        json={"email": SIGNUP_PAYLOAD["email"], "password": SIGNUP_PAYLOAD["password"]},
    )
    refresh_token = login_res.json()["data"]["refresh_token"]

    res = client.post("/auth/refresh", json={"refresh_token": refresh_token})
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert "access_token" in body["data"]
    assert "refresh_token" in body["data"]


def test_refresh_fail_when_token_invalid(client):
    res = client.post("/auth/refresh", json={"refresh_token": "invalid.token.value"})
    assert res.status_code == 401
    body = res.json()
    assert body["success"] is False
    assert body["error"]["code"] == "AUTH_TOKEN_INVALID"
