from marshmallow import Schema, fields, validate

from app.schemas.user import UserSchema


class ProfileUpdateSchema(Schema):
    display_name = fields.Str(
        data_key="displayName",
        allow_none=True,
        validate=validate.Length(min=1, max=150),
        metadata={"description": "Отображаемое имя.", "example": "Brandon Turner"},
    )
    bio = fields.Str(
        allow_none=True,
        validate=validate.Length(max=500),
        metadata={"description": "Краткая информация о пользователе.", "example": "Student of web programming."},
    )
    avatar_file_id = fields.UUID(
        data_key="avatarFileId",
        allow_none=True,
        metadata={"description": "UUID файла-аватара, предварительно загруженного через POST /files.", "example": "b20d1b3c-0d23-4b20-9e8a-9b49c8443c49"},
    )


class ProfileResponseSchema(UserSchema):
    pass
