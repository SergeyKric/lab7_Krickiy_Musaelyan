from uuid import uuid4

from mongoengine import BooleanField, Document, IntField, StringField, UUIDField

from app.models.mixins import SoftDeleteMixin, TimestampMixin


class FileMetadata(TimestampMixin, SoftDeleteMixin, Document):
    """Metadata of a file stored in MinIO.

    The binary file itself is never stored in MongoDB or in the application
    filesystem. MongoDB keeps only searchable metadata and ownership data.
    """

    id = UUIDField(primary_key=True, binary=False, default=uuid4)
    user_id = StringField(required=True)
    original_name = StringField(required=True, max_length=255)
    object_key = StringField(required=True, unique=True)
    size = IntField(required=True, min_value=0)
    mimetype = StringField(required=True, max_length=120)
    bucket = StringField(required=True, max_length=120)
    is_avatar = BooleanField(default=False, required=True)

    meta = {
        "collection": "files",
        "indexes": [
            "user_id",
            "deleted_at",
            "object_key",
            {
                "fields": ["user_id", "deleted_at", "created_at"],
                "name": "ix_files_user_deleted_created",
            },
        ],
    }
