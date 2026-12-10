"""Rate limiting with an optional Redis backend.

RATE_LIMIT_BACKEND=auto (default): use Redis when REDIS_URL is reachable,
fall back to the database buckets otherwise. `redis` and `db` force one path.
"""
import datetime as dt

from flask import current_app

from app.extensions import db
from app.models.importing import RateLimitBucket

_redis_client = None
_redis_failed = False


def _redis():
    global _redis_client, _redis_failed
    if _redis_failed:
        return None
    if _redis_client is not None:
        return _redis_client
    try:
        import redis as redis_lib

        _redis_client = redis_lib.Redis.from_url(
            current_app.config["REDIS_URL"], socket_connect_timeout=1, socket_timeout=1
        )
        _redis_client.ping()
        return _redis_client
    except Exception:
        _redis_failed = True
        _redis_client = None
        return None


def hit(bucket_key: str, max_hits: int, window_seconds: int) -> bool:
    backend = current_app.config.get("RATE_LIMIT_BACKEND", "auto")
    client = None if backend == "db" else _redis()
    if client is not None and backend in ("auto", "redis"):
        window_key = f"rl:{bucket_key}:{int(dt.datetime.now(dt.timezone.utc).timestamp()) // window_seconds}"
        try:
            count = client.incr(window_key)
            if count == 1:
                client.expire(window_key, window_seconds)
            return count <= max_hits
        except Exception:
            pass
    return _db_hit(bucket_key, max_hits, window_seconds)


def _db_hit(bucket_key: str, max_hits: int, window_seconds: int) -> bool:
    now = dt.datetime.now(dt.timezone.utc)
    window_start = now - dt.timedelta(seconds=window_seconds)
    bucket = (
        db.session.query(RateLimitBucket)
        .filter(
            RateLimitBucket.bucket_key == bucket_key,
            RateLimitBucket.window_start > window_start,
        )
        .first()
    )
    if bucket is None:
        bucket = RateLimitBucket(bucket_key=bucket_key, window_start=now, hits=0)
        db.session.add(bucket)
    bucket.hits += 1
    db.session.commit()
    return bucket.hits <= max_hits


def clear(bucket_key: str) -> None:
    db.session.query(RateLimitBucket).filter(
        RateLimitBucket.bucket_key == bucket_key
    ).delete()
    db.session.commit()
