import os

os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key")

import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from jose import jwt

from app.core.config import settings
from app.core.security import get_current_user


def _creds(claims):
    token = jwt.encode({"exp": 4102444800, **claims}, settings.jwt_secret_key, algorithm="HS256")
    return HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)


def test_int_user_id_ok():
    assert get_current_user(_creds({"user_id": 5})) == 5


@pytest.mark.parametrize("uid", ["5", None, True, 1.5])
def test_non_int_user_id_rejected(uid):
    with pytest.raises(HTTPException) as e:
        get_current_user(_creds({"user_id": uid}))
    assert e.value.status_code == 401
