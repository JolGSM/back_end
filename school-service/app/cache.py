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


MAX_ENTRIES = 1000


def set_cache(key: str, data: Any, ttl: int = 3600) -> None:
    # 임의 날짜/반 조합으로 메모리가 무한히 늘지 않도록 상한을 둔다 (가장 오래된 항목부터 제거)
    while len(_cache) >= MAX_ENTRIES and key not in _cache:
        del _cache[next(iter(_cache))]
    _cache[key] = (datetime.now(timezone.utc) + timedelta(seconds=ttl), data)
