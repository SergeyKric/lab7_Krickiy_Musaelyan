from marshmallow import Schema, fields


class UserSchema(Schema):
    id = fields.Str(dump_only=True, metadata={"description": "MongoDB ObjectId user identifier.", "example": "6638f1f35c3ecfbe1c2a0000"})
    email = fields.Email(
        allow_none=True,
        metadata={"description": "User email address.", "example": "student@example.com"},
    )
    phone = fields.Str(
        allow_none=True,
        metadata={"description": "User phone number.", "example": "+79991234567"},
    )
    first_name = fields.Str(dump_only=True, allow_none=True, data_key="firstName", metadata={"description": "First name.", "example": "Brandon"})
    last_name = fields.Str(dump_only=True, allow_none=True, data_key="lastName", metadata={"description": "Last name.", "example": "Turner"})
    display_name = fields.Str(dump_only=True, allow_none=True, data_key="displayName", metadata={"description": "Display name.", "example": "Brandon Turner"})
    bio = fields.Str(dump_only=True, allow_none=True, metadata={"description": "User profile bio.", "example": "Student of web programming."})
    avatar_file_id = fields.Str(dump_only=True, allow_none=True, data_key="avatarFileId", metadata={"description": "Avatar file UUID.", "example": "b20d1b3c-0d23-4b20-9e8a-9b49c8443c49"})
    avatar_url = fields.Method("get_avatar_url", dump_only=True, data_key="avatarUrl", metadata={"description": "Avatar download URL.", "example": "/files/b20d1b3c-0d23-4b20-9e8a-9b49c8443c49"})
    created_at = fields.DateTime(
        dump_only=True,
        data_key="createdAt",
        metadata={"description": "Creation timestamp.", "example": "2026-05-01T10:15:30", "format": "date-time"},
    )
    updated_at = fields.DateTime(
        dump_only=True,
        data_key="updatedAt",
        metadata={"description": "Last update timestamp.", "example": "2026-05-01T10:15:30", "format": "date-time"},
    )

    def get_avatar_url(self, obj):
        avatar_file_id = getattr(obj, "avatar_file_id", None) if not isinstance(obj, dict) else obj.get("avatar_file_id") or obj.get("avatarFileId")
        return f"/files/{avatar_file_id}" if avatar_file_id else None
