from datetime import datetime, timedelta, timezone
from typing import Any

_cache: dict[str, tuple[datetime, Any]] = {}


def get_cache(key: str) -> Any | None:
    if key in _cache:
        expires_at, data = _cache[key]
        if datetime.now(timezone.utc) < expires_at:
            return data
        del _cache[key]
    return None


def set_cache(key: str, data: Any, ttl: int = 3600) -> None:
    _cache[key] = (datetime.now(timezone.utc) + timedelta(seconds=ttl), data)
