from datetime import datetime, timedelta
from typing import Any

_cache: dict[str, tuple[datetime, Any]] = {}


def get_cache(key: str) -> Any | None:
    if key in _cache:
        expires_at, data = _cache[key]
        if datetime.utcnow() < expires_at:
            return data
        del _cache[key]
    return None


def set_cache(key: str, data: Any, ttl: int = 3600) -> None:
    _cache[key] = (datetime.utcnow() + timedelta(seconds=ttl), data)
