from __future__ import annotations

from datetime import datetime, timedelta, timezone
import secrets

import jwt
from flask import current_app
from mongoengine import NotUniqueError

from app.common.cache.cache_keys import CacheKeys
from app.common.cache.cache_service import CacheService
from app.auth.jwt_utils import decode_refresh_token, generate_access_token, generate_refresh_token
from app.auth.password_utils import hash_password, verify_password
from app.auth.token_utils import hash_token
from app.errors import ConflictError, UnauthorizedError
from app.models.auth_token import AuthToken
from app.models.password_reset_token import PasswordResetToken
from app.models.user import User
from app.services.user_service import UserService


def _now():
    return datetime.now(timezone.utc)


class AuthService:
    @staticmethod
    def hash_raw_token(token: str) -> str:
        return hash_token(token)

    @staticmethod
    def get_active_token_by_hash(token_hash: str, token_type: str):
        return AuthToken.objects(
            token_hash=token_hash, token_type=token_type, revoked=False, deleted_at=None, expires_at__gt=_now()
        ).first()

    @staticmethod
    def _store_token(user_id: str, token_type: str, raw_token: str, jti: str, expires_at: datetime):
        return AuthToken(
            user_id=str(user_id), token_type=token_type, jti=jti, token_hash=hash_token(raw_token),
            expires_at=expires_at, revoked=False
        ).save()

    @staticmethod
    def _access_token_ttl_seconds(expires_at: datetime) -> int:
        ttl = int((expires_at - _now()).total_seconds())
        return max(ttl, 1)

    @staticmethod
    def _store_access_session(user_id: str, jti: str, expires_at: datetime):
        key = CacheKeys.access_session(user_id, jti)
        value = {"userId": str(user_id), "jti": jti, "type": "access"}
        CacheService.set(key, value, AuthService._access_token_ttl_seconds(expires_at))

    @staticmethod
    def _store_refresh_session(user_id: str, jti: str):
        key = CacheKeys.refresh_session(user_id, jti)
        value = {"userId": str(user_id), "jti": jti, "type": "refresh"}
        CacheService.set(key, value, current_app.config["REFRESH_TOKEN_TTL_SECONDS"])

    @staticmethod
    def validate_access_session(user_id: str, jti: str):
        key = CacheKeys.access_session(user_id, jti)
        exists = CacheService.exists(key)
        if exists is None:
            current_app.logger.warning("Redis access-session check failed for user_id=%s", user_id)
            raise UnauthorizedError("Access session store is unavailable.")
        if not exists:
            raise UnauthorizedError("Access token was revoked or not found.")

    @staticmethod
    def _issue_token_pair(user_id: str):
        user_id = str(user_id)
        access_token, access_jti, access_expires_at = generate_access_token(user_id)
        refresh_token, refresh_jti, refresh_expires_at = generate_refresh_token(user_id)
        AuthService._store_token(user_id, "access", access_token, access_jti, access_expires_at)
        AuthService._store_token(user_id, "refresh", refresh_token, refresh_jti, refresh_expires_at)
        AuthService._store_access_session(user_id, access_jti, access_expires_at)
        AuthService._store_refresh_session(user_id, refresh_jti)
        return {
            "access_token": access_token, "refresh_token": refresh_token,
            "access_expires_at": access_expires_at, "refresh_expires_at": refresh_expires_at,
        }

    @staticmethod
    def _revoke_token_record(token_record: AuthToken | None):
        if token_record is None:
            return
        token_record.revoked = True
        token_record.deleted_at = _now()
        token_record.save()

    @staticmethod
    def _revoke_raw_token(raw_token: str | None, token_type: str):
        if not raw_token:
            return
        AuthService._revoke_token_record(AuthService.get_active_token_by_hash(hash_token(raw_token), token_type))

    @staticmethod
    def _revoke_all_user_tokens(user_id: str):
        AuthToken.objects(user_id=str(user_id), revoked=False, deleted_at=None).update(set__revoked=True, set__deleted_at=_now())

    @staticmethod
    def register(data: dict):
        email = data.get("email")
        phone = data.get("phone")
        password = data["password"]
        if email and UserService.get_by_email(email):
            raise ConflictError("User with this email already exists.")
        if phone and UserService.get_by_phone(phone):
            raise ConflictError("User with this phone already exists.")
        password_hash, password_salt = hash_password(password)
        try:
            user = User(email=email, phone=phone, password_hash=password_hash, password_salt=password_salt).save()
            tokens = AuthService._issue_token_pair(str(user.id))
        except NotUniqueError as error:
            raise ConflictError("User conflicts with existing data.") from error
        return user, tokens

    @staticmethod
    def login(data: dict):
        user = UserService.get_by_contact(email=data.get("email"), phone=data.get("phone"))
        if user is None or not user.password_hash or not verify_password(data["password"], user.password_hash):
            raise UnauthorizedError("Invalid credentials.")
        return user, AuthService._issue_token_pair(str(user.id))

    @staticmethod
    def refresh(refresh_token: str | None):
        if not refresh_token:
            raise UnauthorizedError("Refresh token is missing.")
        try:
            payload = decode_refresh_token(refresh_token)
        except jwt.ExpiredSignatureError as exc:
            raise UnauthorizedError("Refresh token expired.") from exc
        except jwt.InvalidTokenError as exc:
            raise UnauthorizedError("Refresh token is invalid.") from exc
        if payload.get("type") != "refresh":
            raise UnauthorizedError("Invalid refresh token type.")
        user_id = str(payload["sub"])
        refresh_jti = payload.get("jti")
        if not refresh_jti:
            raise UnauthorizedError("Refresh token session identifier is missing.")
        refresh_session_key = CacheKeys.refresh_session(user_id, refresh_jti)
        refresh_session_exists = CacheService.exists(refresh_session_key)
        if refresh_session_exists is None:
            raise UnauthorizedError("Refresh session store is unavailable.")
        if not refresh_session_exists:
            raise UnauthorizedError("Refresh token was revoked or not found.")
        stored_refresh = AuthService.get_active_token_by_hash(hash_token(refresh_token), token_type="refresh")
        if stored_refresh is None:
            raise UnauthorizedError("Refresh token was revoked or not found.")
        user = UserService.get_active_user_by_id(user_id)
        if user is None:
            raise UnauthorizedError("User for refresh token was not found.")
        AuthService._revoke_token_record(stored_refresh)
        CacheService.delete(refresh_session_key)
        return user, AuthService._issue_token_pair(str(user.id))

    @staticmethod
    def oauth_login(user: User):
        return user, AuthService._issue_token_pair(str(user.id))

    @staticmethod
    def logout_current_session(access_token: str | None, refresh_token: str | None):
        AuthService._revoke_raw_token(access_token, "access")
        AuthService._revoke_raw_token(refresh_token, "refresh")
        if refresh_token:
            try:
                payload = decode_refresh_token(refresh_token)
                user_id = str(payload["sub"])
                refresh_jti = payload.get("jti")
                if refresh_jti:
                    CacheService.delete(CacheKeys.refresh_session(user_id, refresh_jti))
            except jwt.InvalidTokenError:
                current_app.logger.info("Refresh session invalidation skipped: refresh token is invalid.")

    @staticmethod
    def logout_access_session(user_id: str, jti: str):
        CacheService.delete(CacheKeys.access_session(user_id, jti))
        CacheService.delete(CacheKeys.user_profile(user_id))

    @staticmethod
    def logout_all_sessions(user_id: str):
        AuthService._revoke_all_user_tokens(user_id)
        CacheService.delete_by_pattern(CacheKeys.access_sessions_pattern(user_id))
        CacheService.delete_by_pattern(CacheKeys.refresh_sessions_pattern(user_id))
        CacheService.delete(CacheKeys.user_profile(user_id))

    @staticmethod
    def forgot_password(email: str):
        user = UserService.get_by_email(email)
        if user is None:
            return None
        raw_token = secrets.token_urlsafe(48)
        PasswordResetToken(
            user_id=str(user.id), token_hash=hash_token(raw_token), expires_at=_now() + timedelta(hours=1)
        ).save()
        return raw_token

    @staticmethod
    def reset_password(reset_token: str, new_password: str):
        token = PasswordResetToken.objects(token_hash=hash_token(reset_token), used=False, deleted_at=None).first()
        if token is None or token.expires_at < _now():
            raise UnauthorizedError("Invalid or expired reset token.")
        user = UserService.get_active_user_by_id(token.user_id)
        if user is None:
            raise UnauthorizedError("User for reset token was not found.")
        password_hash, password_salt = hash_password(new_password)
        user.password_hash = password_hash
        user.password_salt = password_salt
        user.save()
        token.mark_used()
        AuthService._revoke_all_user_tokens(str(user.id))
        CacheService.delete_by_pattern(CacheKeys.access_sessions_pattern(str(user.id)))
        CacheService.delete_by_pattern(CacheKeys.refresh_sessions_pattern(str(user.id)))
        CacheService.delete(CacheKeys.user_profile(str(user.id)))
        return user
