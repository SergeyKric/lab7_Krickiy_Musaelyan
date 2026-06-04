from mongoengine import (
    Document,
    StringField
)

from app.models.mixins import (
    SoftDeleteMixin,
    TimestampMixin
)


class Item(TimestampMixin, SoftDeleteMixin, Document):
    meta = {
        "collection": "items",
        "indexes": [
            "owner_id",
            "deleted_at",
            {
                "fields": [
                    "owner_id",
                    "name",
                    "deleted_at"
                ],
                "name": "ix_items_owner_name_deleted"
            }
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

    status = StringField(
        max_length=50,
        null=True
    )

    def __repr__(self):
        return f"<Item {self.name}>"