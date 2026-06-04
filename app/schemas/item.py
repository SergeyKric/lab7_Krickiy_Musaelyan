from marshmallow import Schema, fields, validate

from app.schemas.common import PaginationMetaSchema, PaginationSchema


class ItemSchema(Schema):
    id = fields.Str(dump_only=True, metadata={"description": "MongoDB ObjectId item identifier.", "example": "6638f1f35c3ecfbe1c2a0001"})
    owner_id = fields.Str(dump_only=True, metadata={"description": "Owner MongoDB ObjectId.", "example": "6638f1f35c3ecfbe1c2a0000"})
    name = fields.Str(
        required=True,
        validate=validate.Length(min=1, max=150),
        metadata={"description": "Item name.", "example": "Notebook"},
    )
    description = fields.Str(
        allow_none=True,
        load_default=None,
        metadata={"description": "Item description.", "example": "Paper notes"},
    )
    status = fields.Str(
        allow_none=True,
        load_default=None,
        validate=validate.Length(min=1, max=50),
        metadata={"description": "Item status.", "example": "active"},
    )
    created_at = fields.DateTime(
        dump_only=True,
        metadata={"description": "Creation timestamp.", "example": "2026-05-01T10:15:30", "format": "date-time"},
    )
    updated_at = fields.DateTime(
        dump_only=True,
        metadata={"description": "Last update timestamp.", "example": "2026-05-01T10:15:30", "format": "date-time"},
    )


class ItemPatchSchema(Schema):
    name = fields.Str(
        validate=validate.Length(min=1, max=150),
        metadata={"description": "Item name.", "example": "Notebook"},
    )
    description = fields.Str(
        allow_none=True,
        metadata={"description": "Item description.", "example": "Updated notes"},
    )
    status = fields.Str(
        allow_none=True,
        validate=validate.Length(min=1, max=50),
        metadata={"description": "Item status.", "example": "archived"},
    )


class ItemPaginationSchema(PaginationSchema):
    pass


class ItemListSchema(Schema):
    data = fields.List(fields.Nested(ItemSchema), required=True, metadata={"description": "Items collection."})
    meta = fields.Nested(PaginationMetaSchema, required=True, metadata={"description": "Pagination metadata."})
