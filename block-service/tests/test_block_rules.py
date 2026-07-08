import os

os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key")
os.environ.setdefault("DATABASE_URL", "mysql+pymysql://placeholder:placeholder@localhost/test")

from unittest.mock import patch, MagicMock
import pytest
from datetime import datetime, timezone
from fastapi.testclient import TestClient

from app.main import app
from app.core.security import get_current_user
from app.db.session import get_db
from app.models.block_rule import BlockRule

NOW = datetime.now(timezone.utc)


def make_rule(**kwargs):
    defaults = {
        "rule_id": 1,
        "user_id": 1,
        "url_pattern": "youtube.com",
        "is_active": True,
        "created_at": NOW,
    }
    defaults.update(kwargs)
    rule = MagicMock(spec=BlockRule)
    for k, v in defaults.items():
        setattr(rule, k, v)
    return rule


app.dependency_overrides[get_current_user] = lambda: 1
app.dependency_overrides[get_db] = lambda: MagicMock()


@pytest.fixture
def client():
    return TestClient(app)


def test_create_rule_success(client):
    rule = make_rule()
    with patch("app.services.block_service.BlockRuleRepository") as MockRepo:
        MockRepo.return_value.create.return_value = rule
        res = client.post("/block-rules", json={"url_pattern": "youtube.com"})
    assert res.status_code == 201
    body = res.json()
    assert body["success"] is True
    assert body["data"]["url_pattern"] == "youtube.com"


def test_get_rules_success(client):
    rules = [make_rule(rule_id=1), make_rule(rule_id=2, url_pattern="instagram.com")]
    with patch("app.services.block_service.BlockRuleRepository") as MockRepo:
        MockRepo.return_value.get_by_user.return_value = rules
        res = client.get("/block-rules")
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert len(body["data"]) == 2


def test_update_rule_success(client):
    rule = make_rule()
    updated = make_rule(url_pattern="youtube.com/shorts", is_active=False)
    with patch("app.services.block_service.BlockRuleRepository") as MockRepo:
        MockRepo.return_value.get_by_id.return_value = rule
        MockRepo.return_value.update.return_value = updated
        res = client.patch("/block-rules/1", json={"url_pattern": "youtube.com/shorts", "is_active": False})
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert body["data"]["url_pattern"] == "youtube.com/shorts"
    assert body["data"]["is_active"] is False


def test_update_rule_fail_when_not_found(client):
    with patch("app.services.block_service.BlockRuleRepository") as MockRepo:
        MockRepo.return_value.get_by_id.return_value = None
        res = client.patch("/block-rules/999", json={"url_pattern": "test.com"})
    assert res.status_code == 404
    body = res.json()
    assert body["success"] is False
    assert body["error"]["code"] == "BLOCK_RULE_NOT_FOUND"


def test_update_rule_fail_when_forbidden(client):
    rule = make_rule(user_id=999)
    with patch("app.services.block_service.BlockRuleRepository") as MockRepo:
        MockRepo.return_value.get_by_id.return_value = rule
        res = client.patch("/block-rules/1", json={"url_pattern": "test.com"})
    assert res.status_code == 403
    body = res.json()
    assert body["success"] is False
    assert body["error"]["code"] == "BLOCK_RULE_FORBIDDEN"


def test_delete_rule_success(client):
    rule = make_rule()
    with patch("app.services.block_service.BlockRuleRepository") as MockRepo:
        MockRepo.return_value.get_by_id.return_value = rule
        res = client.delete("/block-rules/1")
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert body["data"] == {}


def test_delete_rule_fail_when_not_found(client):
    with patch("app.services.block_service.BlockRuleRepository") as MockRepo:
        MockRepo.return_value.get_by_id.return_value = None
        res = client.delete("/block-rules/999")
    assert res.status_code == 404
    body = res.json()
    assert body["success"] is False
    assert body["error"]["code"] == "BLOCK_RULE_NOT_FOUND"


def test_delete_rule_fail_when_forbidden(client):
    rule = make_rule(user_id=999)
    with patch("app.services.block_service.BlockRuleRepository") as MockRepo:
        MockRepo.return_value.get_by_id.return_value = rule
        res = client.delete("/block-rules/1")
    assert res.status_code == 403
    body = res.json()
    assert body["success"] is False
    assert body["error"]["code"] == "BLOCK_RULE_FORBIDDEN"
