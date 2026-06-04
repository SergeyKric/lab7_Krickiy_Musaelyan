from __future__ import annotations

import secrets

from flask import Blueprint, current_app, g, jsonify, make_response, redirect, request

from app.auth.cookies import REFRESH_COOKIE_NAME, clear_auth_cookies, set_auth_cookies
from app.auth.decorators import require_auth
from app.auth.oauth import (
    build_yandex_authorize_url,
    exchange_yandex_code_for_token,
    fetch_yandex_user_info,
)
from app.routes.common import get_json_payload
from app.schemas.auth import (
    AuthResponseSchema,
    ForgotPasswordSchema,
    LoginSchema,
    RegisterSchema,
    ResetPasswordSchema,
)
from app.services.auth_service import AuthService
from app.services.user_service import UserService


auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


def _auth_success_response(user, tokens, message: str, status_code: int = 200):
    response = make_response(
        jsonify(AuthResponseSchema().dump({"user": user, "message": message})),
        status_code,
    )
    set_auth_cookies(
        response,
        tokens["access_token"],
        tokens["refresh_token"],
        tokens["access_expires_at"],
        tokens["refresh_expires_at"],
    )
    return response


@auth_bp.route("/register", methods=["POST"], strict_slashes=False)
def register():
    data = RegisterSchema().load(get_json_payload())
    user, tokens = AuthService.register(data)
    return _auth_success_response(user, tokens, "Registration successful.", 201)


@auth_bp.route("/login", methods=["POST"], strict_slashes=False)
def login():
    data = LoginSchema().load(get_json_payload())
    user, tokens = AuthService.login(data)
    return _auth_success_response(user, tokens, "Login successful.", 200)


@auth_bp.route("/refresh", methods=["POST"], strict_slashes=False)
def refresh():
    refresh_token = request.cookies.get(REFRESH_COOKIE_NAME)
    user, tokens = AuthService.refresh(refresh_token)
    return _auth_success_response(user, tokens, "Tokens refreshed.", 200)


@auth_bp.route("/whoami", methods=["GET"], strict_slashes=False)
@require_auth
def whoami():
    return jsonify(UserService.get_profile(g.current_user.id)), 200


@auth_bp.route("/logout", methods=["POST"], strict_slashes=False)
@require_auth
def logout():
    access_token = g.get("current_access_token") or request.cookies.get("access_token")
    refresh_token = request.cookies.get("refresh_token")
    AuthService.logout_current_session(access_token, refresh_token)
    AuthService.logout_access_session(g.current_user.id, g.current_token_jti)
    response = make_response(jsonify({"message": "Logged out successfully."}), 200)
    clear_auth_cookies(response)
    return response


@auth_bp.route("/logout-all", methods=["POST"], strict_slashes=False)
@require_auth
def logout_all():
    AuthService.logout_all_sessions(g.current_user.id)
    response = make_response(jsonify({"message": "All sessions logged out successfully."}), 200)
    clear_auth_cookies(response)
    return response


@auth_bp.route("/forgot-password", methods=["POST"], strict_slashes=False)
def forgot_password():
    data = ForgotPasswordSchema().load(get_json_payload())
    raw_reset_token = AuthService.forgot_password(data["email"])

    payload = {"message": "If the account exists, password reset instructions have been generated."}
    if current_app.config.get("FLASK_ENV") == "development" and raw_reset_token:
        payload["resetToken"] = raw_reset_token
    return jsonify(payload), 200


@auth_bp.route("/reset-password", methods=["POST"], strict_slashes=False)
def reset_password():
    data = ResetPasswordSchema().load(get_json_payload())
    AuthService.reset_password(data["reset_token"], data["new_password"])
    response = make_response(jsonify({"message": "Password has been reset successfully."}), 200)
    clear_auth_cookies(response)
    return response


@auth_bp.route("/oauth/<string:provider>", methods=["GET"], strict_slashes=False)
def oauth_start(provider: str):
    if provider != "yandex":
        return jsonify({"error": "Bad Request", "details": "Unsupported OAuth provider."}), 400

    state = secrets.token_urlsafe(32)
    authorize_url = build_yandex_authorize_url(state)
    response = redirect(authorize_url, code=302)
    response.set_cookie(
        "oauth_state",
        state,
        httponly=True,
        secure=current_app.config["JWT_COOKIE_SECURE"],
        samesite=current_app.config["JWT_COOKIE_SAMESITE"],
        max_age=600,
        path="/",
    )
    return response


@auth_bp.route("/oauth/<string:provider>/callback", methods=["GET"], strict_slashes=False)
def oauth_callback(provider: str):
    state = request.args.get("state")
    code = request.args.get("code")
    cookie_state = request.cookies.get("oauth_state")

    if provider != "yandex" or not code or not state or state != cookie_state:
        return jsonify({"error": "Unauthorized", "details": "Invalid OAuth callback."}), 401

    provider_token = exchange_yandex_code_for_token(code)
    provider_user = fetch_yandex_user_info(provider_token["access_token"])

    yandex_id = provider_user.get("id")
    email = provider_user.get("default_email")
    if not yandex_id:
        return jsonify({"error": "Unauthorized", "details": "Yandex account identifier was not provided."}), 401

    user = UserService.get_by_yandex_id(yandex_id)
    if user is None:
        user = UserService.create(email=email, yandex_id=yandex_id)

    user, tokens = AuthService.oauth_login(user)
    response = redirect(current_app.config["FRONTEND_URL"], code=302)
    response.delete_cookie("oauth_state", path="/")
    set_auth_cookies(
        response,
        tokens["access_token"],
        tokens["refresh_token"],
        tokens["access_expires_at"],
        tokens["refresh_expires_at"],
    )
    return response
