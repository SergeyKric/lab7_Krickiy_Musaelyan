from datetime import datetime, timezone

from mongoengine import DateTimeField


def utc_now():
    return datetime.now(timezone.utc)


class TimestampMixin:
    created_at = DateTimeField(
        default=utc_now,
        required=True
    )

    updated_at = DateTimeField(
        default=utc_now,
        required=True
    )

    def save(self, *args, **kwargs):
        self.updated_at = utc_now()
        return super().save(*args, **kwargs)


class SoftDeleteMixin:
    deleted_at = DateTimeField(
        null=True
    )

    def soft_delete(self):
        self.deleted_at = utc_now()
        self.save()

    @property
    def is_deleted(self):
        return self.deleted_at is not None