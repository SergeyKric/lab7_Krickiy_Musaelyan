from marshmallow import Schema, fields, validate


class PaginationSchema(Schema):
    page = fields.Int(
        load_default=1,
        validate=validate.Range(min=1),
        metadata={"description": "Page number.", "example": 1},
    )
    limit = fields.Int(
        load_default=10,
        validate=validate.Range(min=1, max=100),
        metadata={"description": "Items per page.", "example": 10},
    )


class PaginationMetaSchema(Schema):
    total = fields.Int(required=True, metadata={"description": "Total records count.", "example": 25, "format": "int64"})
    page = fields.Int(required=True, metadata={"description": "Current page number.", "example": 1})
    limit = fields.Int(required=True, metadata={"description": "Items per page.", "example": 10})
    total_pages = fields.Int(
        required=True,
        data_key="totalPages",
        metadata={"description": "Total pages count.", "example": 3},
    )


class MessageSchema(Schema):
    message = fields.Str(required=True, metadata={"description": "Human-readable status message.", "example": "Done."})


class ErrorSchema(Schema):
    error = fields.Str(required=True, metadata={"description": "Error title.", "example": "Unauthorized"})
    message = fields.Str(
        required=False,
        metadata={"description": "Human-readable error message.", "example": "Authentication required"},
    )
    details = fields.Raw(
        required=False,
        metadata={"description": "Validation details or error description.", "example": "Access token is missing."},
    )
    statusCode = fields.Int(required=False, metadata={"description": "HTTP status code.", "example": 401})
