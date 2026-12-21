"""실제 DB(SQLite)로 검증하는 테스트.

test_block_rules.py 는 MagicMock 으로 라우터/서비스 계층만 확인한다.
여기서는 모킹으로는 확인할 수 없는 것만 다룬다:
  - url_pattern 정규화가 실제로 저장되는지
  - (user_id, url_pattern) 유니크 제약이 동작하는지 (409)
"""

from tests.conftest import OTHER_USER_ID


def create_rule(client, pattern="youtube.com"):
    return client.post("/block-rules", json={"url_pattern": pattern})


def test_normalized_pattern_is_persisted(db_client):
    res = create_rule(db_client, "https://www.YouTube.com/watch?v=abc")
    assert res.status_code == 201
    assert res.json()["data"]["url_pattern"] == "www.youtube.com"

    # 조회해도 정규화된 값이어야 에이전트가 DNS 질의와 대조할 수 있다
    rules = db_client.get("/block-rules").json()["data"]
    assert [r["url_pattern"] for r in rules] == ["www.youtube.com"]


def test_duplicate_rule_returns_409(db_client):
    assert create_rule(db_client).status_code == 201

    # 정규화하면 같은 도메인이 되는 입력
    res = create_rule(db_client, "https://youtube.com/")
    assert res.status_code == 409
    assert res.json()["error"]["code"] == "BLOCK_RULE_DUPLICATE"


def test_same_pattern_allowed_for_different_user(db_client, auth_user):
    assert create_rule(db_client).status_code == 201

    # 유니크 제약은 (user_id, url_pattern) 조합이므로 다른 사용자는 허용돼야 한다
    auth_user["id"] = OTHER_USER_ID
    assert create_rule(db_client).status_code == 201


def test_invalid_pattern_is_rejected(db_client):
    assert create_rule(db_client, "localhost").status_code == 422
    assert create_rule(db_client, "오타").status_code == 422


def test_rules_are_isolated_per_user(db_client, auth_user):
    create_rule(db_client, "youtube.com")

    auth_user["id"] = OTHER_USER_ID
    assert db_client.get("/block-rules").json()["data"] == []
