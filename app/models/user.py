from mongoengine import BooleanField, Document, EmailField, StringField

from app.models.mixins import SoftDeleteMixin, TimestampMixin


class User(TimestampMixin, SoftDeleteMixin, Document):
    email = EmailField(required=False, unique=True, sparse=True, null=True)
    phone = StringField(unique=True, sparse=True, null=True)
    yandex_id = StringField(unique=True, sparse=True, null=True)

    password_hash = StringField(null=True)
    password_salt = StringField(null=True)

    first_name = StringField(max_length=100, null=True)
    last_name = StringField(max_length=100, null=True)
    display_name = StringField(max_length=150, null=True)
    bio = StringField(max_length=500, null=True)
    avatar_file_id = StringField(null=True)

    is_deleted = BooleanField(default=False)

    meta = {
        "collection": "users",
        "indexes": [
            "email",
            "phone",
            "yandex_id",
            "avatar_file_id",
            "deleted_at",
        ],
    }

    def soft_delete(self):
        self.is_deleted = True
        return super().soft_delete()
