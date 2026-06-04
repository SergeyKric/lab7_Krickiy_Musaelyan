from mongoengine import (
    Document,
    StringField,
    DateField,
    BooleanField
)

from app.models.mixins import SoftDeleteMixin, TimestampMixin


class Holiday(TimestampMixin, SoftDeleteMixin, Document):
    meta = {
        "collection": "holidays",
        "indexes": [
            "owner_id",
            "holiday_date",
            "deleted_at"
        ]
    }

    owner_id = StringField(required=True)

    name = StringField(
        max_length=150,
        required=True
    )

    description = StringField(
        null=True
    )

    holiday_date = DateField(required=True)

    is_active = BooleanField(
        default=True,
        required=True
    )

    def __repr__(self):
        return f"<Holiday {self.name}>"
