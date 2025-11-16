import json
import redis
from typing import Any

from app.core.settings import settings # noqa

_pool = redis.ConnectionPool.from_url(settings.redis_url, decode_responses=True)
_redis = redis.Redis(connection_pool=_pool)

def get_json(key: str) -> Any | None:
    raw = _redis.get(key)
    if raw is None:
        return None
    return json.loads(raw)

def set_json(key: str, value: Any, ttl_sec: int | None = 3600) -> None:
    payload = json.dumps(value, ensure_ascii=False)  # keep Unicode
    if ttl_sec:
        _redis.setex(key, ttl_sec, payload)
    else:
        _redis.set(key, payload)

