"""Real end-to-end flow tests with real JWT auth: router -> service -> repository -> SQLite."""
import os

os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key")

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
from app.models.block_rule import BlockRule  # noqa: F401


def tok(uid, **extra):
    return {"Authorization": "Bearer " + jwt.encode({"exp": 4102444800, "user_id": uid, **extra}, settings.jwt_secret_key, algorithm="HS256")}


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


def add(c, pattern, uid=1):
    return c.post("/block-rules", headers=tok(uid), json={"url_pattern": pattern})


def test_auth(c):
    assert c.get("/block-rules").status_code == 401
    assert c.get("/block-rules", headers=tok(1, type="refresh")).status_code == 401


@pytest.mark.parametrize("raw,norm", [
    ("YouTube.com", "youtube.com"),
    ("https://www.YouTube.com/watch?v=1", "www.youtube.com"),
    ("*.example.org", "example.org"),
    ("http://user:pw@foo.com:8080/x#f", "foo.com"),
    ("foo.com.", "foo.com"),
    ("  bar.net  ", "bar.net"),
])
def test_create_normalizes(c, raw, norm):
    r = add(c, raw)
    assert r.status_code == 201
    d = r.json()["data"]
    assert d["url_pattern"] == norm and d["is_active"] is True and d["user_id"] == 1


@pytest.mark.parametrize("raw", ["", "   ", "localhost", "a..b.com", "bad domain.com", "x" * 64 + ".com", "[::1]"])
def test_create_rejects_invalid(c, raw):
    assert add(c, raw).status_code == 422


def test_duplicate_after_normalization_409_but_per_user(c):
    assert add(c, "youtube.com").status_code == 201
    r = add(c, "https://YOUTUBE.com/path")
    assert r.status_code == 409 and r.json()["error"]["code"] == "BLOCK_RULE_DUPLICATE"
    assert add(c, "youtube.com", uid=2).status_code == 201
    assert len(c.get("/block-rules", headers=tok(1)).json()["data"]) == 1


def test_update_flow(c):
    h = tok(1)
    rid = add(c, "a.com").json()["data"]["rule_id"]
    add(c, "b.com")

    r = c.patch(f"/block-rules/{rid}", headers=h, json={"is_active": False})
    assert r.status_code == 200 and r.json()["data"]["is_active"] is False
    assert r.json()["data"]["url_pattern"] == "a.com"

    r = c.patch(f"/block-rules/{rid}", headers=h, json={"url_pattern": "HTTPS://C.com/x"})
    assert r.json()["data"]["url_pattern"] == "c.com" and r.json()["data"]["is_active"] is False

    # empty patch is a no-op
    r = c.patch(f"/block-rules/{rid}", headers=h, json={})
    assert r.status_code == 200 and r.json()["data"]["url_pattern"] == "c.com"

    # renaming onto another own rule -> 409, original intact
    assert c.patch(f"/block-rules/{rid}", headers=h, json={"url_pattern": "b.com"}).status_code == 409
    assert sorted(x["url_pattern"] for x in c.get("/block-rules", headers=h).json()["data"]) == ["b.com", "c.com"]

    assert c.patch(f"/block-rules/{rid}", headers=h, json={"url_pattern": "nodot"}).status_code == 422
    assert c.patch("/block-rules/999", headers=h, json={"is_active": True}).status_code == 404


def test_update_to_same_pattern_is_ok(c):
    rid = add(c, "a.com").json()["data"]["rule_id"]
    assert c.patch(f"/block-rules/{rid}", headers=tok(1), json={"url_pattern": "A.com"}).status_code == 200


def test_delete_and_other_user(c):
    rid = add(c, "a.com").json()["data"]["rule_id"]
    h2 = tok(2)
    assert c.patch(f"/block-rules/{rid}", headers=h2, json={"is_active": False}).status_code == 403
    assert c.delete(f"/block-rules/{rid}", headers=h2).status_code == 403
    assert c.get("/block-rules", headers=h2).json()["data"] == []
    assert c.get("/block-rules", headers=tok(1)).json()["data"][0]["is_active"] is True

    assert c.delete(f"/block-rules/{rid}", headers=tok(1)).status_code == 200
    assert c.delete(f"/block-rules/{rid}", headers=tok(1)).status_code == 404
    # slot freed -> can re-add
    assert add(c, "a.com").status_code == 201
