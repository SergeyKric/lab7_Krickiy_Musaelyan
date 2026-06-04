from datetime import datetime, timezone

from mongoengine import (
    Document,
    StringField,
    DateTimeField,
    BooleanField
)

from app.models.mixins import (
    TimestampMixin,
    SoftDeleteMixin
)


def utc_now():
    return datetime.now(timezone.utc)


class AuthToken(
    TimestampMixin,
    SoftDeleteMixin,
    Document
):
    user_id = StringField(required=True)

    token_type = StringField(
        required=True,
        choices=["access", "refresh"]
    )

    jti = StringField(
        required=True,
        unique=True
    )

    token_hash = StringField(
        required=True,
        unique=True
    )

    revoked = BooleanField(
        default=False
    )

    expires_at = DateTimeField(
        required=True
    )

    meta = {
        "collection": "auth_tokens",
        "indexes": [
            "user_id",
            "token_type",
            "jti",
            "expires_at"
        ]
    }