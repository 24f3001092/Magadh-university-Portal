import datetime as dt
import hashlib
import hmac
import secrets

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from flask import current_app

from app.extensions import db
from app.models.importing import RateLimitBucket
from app.models.user import OtpCode

_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    if not password_hash:
        return False
    try:
        return _hasher.verify(password_hash, password)
    except (VerifyMismatchError, ValueError):
        return False


PASSWORD_MIN_LENGTH = 10


def validate_password(password: str, user_context: dict | None = None) -> list[str]:
    errors = []
    if len(password or "") < PASSWORD_MIN_LENGTH:
        errors.append(f"Password must be at least {PASSWORD_MIN_LENGTH} characters long.")
    if not any(c.isdigit() for c in password or ""):
        errors.append("Password must contain a digit.")
    if not any(c.isalpha() for c in password or ""):
        errors.append("Password must contain a letter.")
    lowered = (password or "").lower()
    for label, value in (user_context or {}).items():
        if value and len(str(value)) >= 4 and str(value).lower() in lowered:
            errors.append(f"Password must not contain your {label}.")
    return errors


def hash_otp(code: str) -> str:
    return hashlib.sha256(code.encode("utf-8")).hexdigest()


def generate_otp() -> str:
    return f"{secrets.randbelow(1000000):06d}"


def issue_otp(user: "object", purpose: str, ttl_seconds: int | None = None) -> tuple[OtpCode, str]:
    app = current_app._get_current_object()
    ttl = ttl_seconds or app.config["OTP_TTL_SECONDS"]
    code = generate_otp()
    otp = OtpCode(
        user_id=user.id,
        purpose=purpose,
        code_hash=hash_otp(code),
        expires_at=dt.datetime.now(dt.timezone.utc) + dt.timedelta(seconds=ttl),
    )
    db.session.add(otp)
    db.session.flush()
    return otp, code


def check_otp(otp: OtpCode, code: str, max_attempts: int) -> tuple[bool, str]:
    if otp is None:
        return False, "OTP not found."
    if otp.is_used():
        return False, "OTP already used."
    if otp.is_expired():
        return False, "OTP expired. Request a new one."
    if otp.attempts >= max_attempts:
        return False, "Too many wrong attempts. Request a new OTP."
    otp.attempts += 1
    if not hmac.compare_digest(otp.code_hash, hash_otp(code or "")):
        db.session.commit()
        return False, "Incorrect OTP."
    otp.consumed_at = dt.datetime.now(dt.timezone.utc)
    return True, "ok"


def rate_limit_hit(bucket_key: str, max_hits: int, window_seconds: int) -> bool:
    """Record a hit and return True when the caller is still under the limit."""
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


def rate_limit_clear(bucket_key: str) -> None:
    db.session.query(RateLimitBucket).filter(
        RateLimitBucket.bucket_key == bucket_key
    ).delete()
    db.session.commit()
