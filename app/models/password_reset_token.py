from mongoengine import (
    Document,
    StringField,
    DateTimeField,
    BooleanField
)

from app.models.mixins import (
    SoftDeleteMixin,
    TimestampMixin
)


class PasswordResetToken(
    TimestampMixin,
    SoftDeleteMixin,
    Document
):
    meta = {
        "collection": "password_reset_tokens",
        "indexes": [
            "user_id",
            "expires_at",
            {
                "fields": ["token_hash"],
                "unique": True
            }
        ]
    }

    user_id = StringField(required=True)

    token_hash = StringField(required=True)

    expires_at = DateTimeField(required=True)

    used = BooleanField(
        default=False,
        required=True
    )

    def mark_used(self):
        self.used = True
        self.save()