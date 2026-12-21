"""DB 기반 테스트(test_block_rules_db.py)용 픽스처.

test_block_rules.py 는 모듈 안에서 자체 client 픽스처를 정의하므로
여기 픽스처의 영향을 받지 않는다. 이름을 db_client 로 따로 둬서
어떤 방식인지 헷갈리지 않게 한다.
"""

import os

os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import get_current_user
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.block_rule import BlockRule  # noqa: F401

TEST_USER_ID = 1
OTHER_USER_ID = 2


@pytest.fixture
def db_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = TestingSession()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture
def auth_user():
    """현재 인증된 사용자. id를 바꾸면 다른 사용자로 요청할 수 있다."""
    return {"id": TEST_USER_ID}


@pytest.fixture
def db_client(db_session, auth_user):
    previous = dict(app.dependency_overrides)
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_current_user] = lambda: auth_user["id"]
    try:
        # 컨텍스트 매니저를 쓰지 않아 lifespan(실제 엔진 create_all)이 돌지 않는다
        yield TestClient(app)
    finally:
        # test_block_rules.py 가 모듈 수준에서 건 오버라이드를 지우지 않도록 복원
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous)
