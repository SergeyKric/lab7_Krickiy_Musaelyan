import os
from dotenv import load_dotenv

load_dotenv()


def _parse_duration_minutes(value: str | None, default: int) -> int:
    if not value:
        return default
    normalized = value.strip().lower()
    if normalized.endswith("m"):
        return int(normalized[:-1])
    return int(normalized)


def _parse_duration_days(value: str | None, default: int) -> int:
    if not value:
        return default
    normalized = value.strip().lower()
    if normalized.endswith("d"):
        return int(normalized[:-1])
    return int(normalized)


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY")
    APP_ENV = os.getenv("APP_ENV", os.getenv("FLASK_ENV", "production"))
    FLASK_ENV = os.getenv("FLASK_ENV", "production")
    NODE_ENV = os.getenv("NODE_ENV")
    SWAGGER_ENABLED = os.getenv("SWAGGER_ENABLED", "false").lower() == "true"

    DB_NAME = os.getenv("DB_NAME", "wp_labs")
    MONGO_URI = os.getenv(
        "MONGO_URI",
        f"mongodb://{os.getenv('DB_USER', 'student')}:{os.getenv('DB_PASSWORD', 'student_secure_password')}@{os.getenv('DB_HOST', 'mongo')}:{os.getenv('DB_PORT', '27017')}/{DB_NAME}?authSource=admin",
    )
    MONGODB_SETTINGS = {"host": MONGO_URI}

    JWT_ACCESS_SECRET = os.getenv("JWT_ACCESS_SECRET")
    JWT_REFRESH_SECRET = os.getenv("JWT_REFRESH_SECRET")
    JWT_ACCESS_EXPIRATION_MINUTES = _parse_duration_minutes(os.getenv("JWT_ACCESS_EXPIRATION", os.getenv("JWT_ACCESS_EXPIRATION_MINUTES")), 15)
    ACCESS_TOKEN_TTL_SECONDS = int(os.getenv("ACCESS_TOKEN_TTL_SECONDS", JWT_ACCESS_EXPIRATION_MINUTES * 60))
    JWT_REFRESH_EXPIRATION_DAYS = _parse_duration_days(os.getenv("JWT_REFRESH_EXPIRATION", os.getenv("JWT_REFRESH_EXPIRATION_DAYS")), 7)
    REFRESH_TOKEN_TTL_SECONDS = JWT_REFRESH_EXPIRATION_DAYS * 24 * 60 * 60
    JWT_COOKIE_SECURE = os.getenv("JWT_COOKIE_SECURE", "false").lower() == "true"
    JWT_COOKIE_SAMESITE = os.getenv("JWT_COOKIE_SAMESITE", "Lax")

    YANDEX_CLIENT_ID = os.getenv("CLIENT_ID", os.getenv("YANDEX_CLIENT_ID"))
    YANDEX_CLIENT_SECRET = os.getenv("CLIENT_SECRET", os.getenv("YANDEX_CLIENT_SECRET"))
    YANDEX_CALLBACK_URL = os.getenv("CALLBACK_URL", os.getenv("YANDEX_CALLBACK_URL"))
    FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:3000")

    REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
    REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))
    REDIS_PASSWORD = os.getenv("REDIS_PASSWORD")
    REDIS_DB = int(os.getenv("REDIS_DB", 0))
    CACHE_TTL_DEFAULT = int(os.getenv("CACHE_TTL_DEFAULT", 300))
    CACHE_TTL_ITEMS = int(os.getenv("CACHE_TTL_ITEMS", os.getenv("CACHE_TTL_DEFAULT", 300)))
    CACHE_TTL_PROFILE = int(os.getenv("CACHE_TTL_PROFILE", os.getenv("CACHE_TTL_DEFAULT", 300)))
    # MinIO / object storage
    MINIO_ENDPOINT = os.getenv("MINIO_ENDPOINT", "minio:9000")
    MINIO_ACCESS_KEY = os.getenv("MINIO_ACCESS_KEY", "minio_admin")
    MINIO_SECRET_KEY = os.getenv("MINIO_SECRET_KEY", "minio_secure_password_change_in_prod")
    MINIO_BUCKET = os.getenv("MINIO_BUCKET", "wp-labs-files")
    MINIO_USE_SSL = os.getenv("MINIO_USE_SSL", "false").lower() == "true"
    MAX_FILE_SIZE = int(os.getenv("MAX_FILE_SIZE", 10 * 1024 * 1024))
    MAX_CONTENT_LENGTH = MAX_FILE_SIZE + int(os.getenv("MULTIPART_OVERHEAD_LIMIT", 1024 * 1024))
    CACHE_TTL_FILES = int(os.getenv("CACHE_TTL_FILES", os.getenv("CACHE_TTL_DEFAULT", 300)))
    ALLOWED_FILE_MIME_TYPES = tuple(
        item.strip()
        for item in os.getenv("ALLOWED_FILE_MIME_TYPES", "image/png,image/jpeg,image/jpg").split(",")
        if item.strip()
    )
