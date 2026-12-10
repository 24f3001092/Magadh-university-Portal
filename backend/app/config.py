import os


def _bool(name: str, default: str = "0") -> bool:
    return os.environ.get(name, default).strip().lower() in ("1", "true", "yes", "on")


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-insecure-key-change-me")
    SESSION_COOKIE_NAME = "magadh_session"
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = _bool("SESSION_COOKIE_SECURE", "1")
    PERMANENT_SESSION_LIFETIME = 60 * 60 * 8
    MAX_CONTENT_LENGTH = 8 * 1024 * 1024
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    DATABASE_URL = os.environ.get(
        "DATABASE_URL", "sqlite:///magadh.db"
    )
    SQLALCHEMY_DATABASE_URI = DATABASE_URL
    REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")

    OTP_TTL_SECONDS = 10 * 60
    OTP_MAX_ATTEMPTS = 5
    LOGIN_RATE_LIMIT = (5, 300)
    OTP_RATE_LIMIT = (3, 600)
    PUBLIC_RESULT_RATE_LIMIT = (30, 60)
    PAYMENT_WEBHOOK_SECRET = os.environ.get("PAYMENT_WEBHOOK_SECRET", "dev-webhook-secret")
    UPLOAD_DIR = os.environ.get("UPLOAD_DIR")
    MOCK_GATEWAY_URL = "/payments/mock"

    STORAGE_BACKEND = os.environ.get("STORAGE_BACKEND", "local")
    S3_ENDPOINT_URL = os.environ.get("S3_ENDPOINT_URL")
    S3_BUCKET = os.environ.get("S3_BUCKET", "magadh-documents")
    S3_ACCESS_KEY = os.environ.get("S3_ACCESS_KEY")
    S3_SECRET_KEY = os.environ.get("S3_SECRET_KEY")
    S3_REGION = os.environ.get("S3_REGION", "us-east-1")

    CELERY_BROKER_URL = os.environ.get("CELERY_BROKER_URL", os.environ.get("REDIS_URL", "redis://localhost:6379/1"))
    RATE_LIMIT_BACKEND = os.environ.get("RATE_LIMIT_BACKEND", "auto")

    DEBUG_OTP_ECHO = _bool("DEBUG_OTP_ECHO", "1")
    prototype_banner = "Prototype. Not an official Magadh University website."


class DevConfig(Config):
    DEBUG = True
    SESSION_COOKIE_SECURE = _bool("SESSION_COOKIE_SECURE", "0")


class TestConfig(Config):
    TESTING = True
    SESSION_COOKIE_SECURE = False
    DEBUG_OTP_ECHO = True
    SECRET_KEY = "test-secret-key"
    SQLALCHEMY_DATABASE_URI = "sqlite://"


def config_from_env():
    env = os.environ.get("FLASK_ENV", "development")
    if env == "test":
        return TestConfig()
    if env == "production":
        return Config()
    return DevConfig()
