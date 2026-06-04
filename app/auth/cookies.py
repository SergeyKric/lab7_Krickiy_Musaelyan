from datetime import datetime

from flask import current_app

ACCESS_COOKIE_NAME = "access_token"
REFRESH_COOKIE_NAME = "refresh_token"


def set_auth_cookies(response, access_token: str, refresh_token: str, access_expires_at: datetime, refresh_expires_at: datetime):
    secure = current_app.config["JWT_COOKIE_SECURE"]
    samesite = current_app.config["JWT_COOKIE_SAMESITE"]

    response.set_cookie(
        ACCESS_COOKIE_NAME,
        access_token,
        httponly=True,
        secure=secure,
        samesite=samesite,
        expires=access_expires_at,
        path="/",
    )
    response.set_cookie(
        REFRESH_COOKIE_NAME,
        refresh_token,
        httponly=True,
        secure=secure,
        samesite=samesite,
        expires=refresh_expires_at,
        path="/",
    )
    return response


def clear_auth_cookies(response):
    response.delete_cookie(ACCESS_COOKIE_NAME, path="/")
    response.delete_cookie(REFRESH_COOKIE_NAME, path="/")
    return response