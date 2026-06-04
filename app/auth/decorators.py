from functools import wraps

from flask import g, request
import jwt

from app.auth.cookies import ACCESS_COOKIE_NAME
from app.auth.jwt_utils import decode_access_token
from app.errors import UnauthorizedError
from app.services.auth_service import AuthService
from app.services.user_service import UserService


def require_auth(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        token = request.cookies.get(ACCESS_COOKIE_NAME)
        if not token:
            auth_header = request.headers.get("Authorization", "")
            if auth_header.lower().startswith("bearer "):
                token = auth_header.split(" ", 1)[1].strip()
        if not token:
            raise UnauthorizedError("Access token is missing.")

        try:
            payload = decode_access_token(token)
        except jwt.ExpiredSignatureError as exc:
            raise UnauthorizedError("Access token expired.") from exc
        except jwt.InvalidTokenError as exc:
            raise UnauthorizedError("Access token is invalid.") from exc

        if payload.get("type") != "access":
            raise UnauthorizedError("Invalid access token type.")

        user_id = str(payload["sub"])
        jti = payload.get("jti")
        if not jti:
            raise UnauthorizedError("Access token session identifier is missing.")

        AuthService.validate_access_session(user_id, jti)

        token_hash = AuthService.hash_raw_token(token)
        stored_token = AuthService.get_active_token_by_hash(token_hash, token_type="access")
        if stored_token is None:
            raise UnauthorizedError("Access token was revoked or not found.")

        user = UserService.get_active_user_by_id(user_id)
        if user is None:
            raise UnauthorizedError("User for access token was not found.")
        g.current_user = user
        g.current_token = stored_token
        g.current_token_jti = jti
        g.current_access_token = token
        return fn(*args, **kwargs)

    return wrapper
