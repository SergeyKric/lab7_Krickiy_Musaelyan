from datetime import datetime, timedelta, timezone
from uuid import uuid4

import jwt
from flask import current_app


def _now() -> datetime:
    return datetime.now(timezone.utc)


def generate_access_token(user_id: str) -> tuple[str, str, datetime]:
    issued_at = _now()
    expires_at = issued_at + timedelta(seconds=current_app.config["ACCESS_TOKEN_TTL_SECONDS"])
    jti = str(uuid4())

    payload = {
        "sub": str(user_id),
        "type": "access",
        "jti": jti,
        "iat": int(issued_at.timestamp()),
        "exp": int(expires_at.timestamp()),
    }

    token = jwt.encode(payload, current_app.config["JWT_ACCESS_SECRET"], algorithm="HS256")
    return token, jti, expires_at


def generate_refresh_token(user_id: str) -> tuple[str, str, datetime]:
    issued_at = _now()
    expires_at = issued_at + timedelta(days=current_app.config["JWT_REFRESH_EXPIRATION_DAYS"])
    jti = str(uuid4())

    payload = {
        "sub": str(user_id),
        "type": "refresh",
        "jti": jti,
        "iat": int(issued_at.timestamp()),
        "exp": int(expires_at.timestamp()),
    }

    token = jwt.encode(payload, current_app.config["JWT_REFRESH_SECRET"], algorithm="HS256")
    return token, jti, expires_at


def decode_access_token(token: str) -> dict:
    return jwt.decode(token, current_app.config["JWT_ACCESS_SECRET"], algorithms=["HS256"])


def decode_refresh_token(token: str) -> dict:
    return jwt.decode(token, current_app.config["JWT_REFRESH_SECRET"], algorithms=["HS256"])
