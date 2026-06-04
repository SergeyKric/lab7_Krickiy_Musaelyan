from urllib.parse import urlencode

import requests
from flask import current_app

YANDEX_AUTHORIZE_URL = "https://oauth.yandex.ru/authorize"
YANDEX_TOKEN_URL = "https://oauth.yandex.ru/token"
YANDEX_USERINFO_URL = "https://login.yandex.ru/info"


def build_yandex_authorize_url(state: str) -> str:
    params = {
        "response_type": "code",
        "client_id": current_app.config["YANDEX_CLIENT_ID"],
        "redirect_uri": current_app.config["YANDEX_CALLBACK_URL"],
        "state": state,
    }
    return f"{YANDEX_AUTHORIZE_URL}?{urlencode(params)}"


def exchange_yandex_code_for_token(code: str) -> dict:
    response = requests.post(
        YANDEX_TOKEN_URL,
        data={
            "grant_type": "authorization_code",
            "code": code,
            "client_id": current_app.config["YANDEX_CLIENT_ID"],
            "client_secret": current_app.config["YANDEX_CLIENT_SECRET"],
        },
        timeout=15,
    )
    response.raise_for_status()
    return response.json()


def fetch_yandex_user_info(provider_access_token: str) -> dict:
    response = requests.get(
        YANDEX_USERINFO_URL,
        headers={"Authorization": f"OAuth {provider_access_token}"},
        params={"format": "json"},
        timeout=15,
    )
    response.raise_for_status()
    return response.json()