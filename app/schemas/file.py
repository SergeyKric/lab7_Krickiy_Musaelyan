from marshmallow import Schema, fields


class FilePublicSchema(Schema):
    id = fields.UUID(dump_only=True, metadata={"description": "UUID файла.", "example": "b20d1b3c-0d23-4b20-9e8a-9b49c8443c49"})
    user_id = fields.Str(dump_only=True, data_key="ownerId", metadata={"description": "ID владельца файла.", "example": "6638f1f35c3ecfbe1c2a0000"})
    original_name = fields.Str(dump_only=True, data_key="originalName", metadata={"description": "Оригинальное имя файла.", "example": "avatar.png"})
    size = fields.Int(dump_only=True, metadata={"description": "Размер файла в байтах.", "example": 204800})
    mimetype = fields.Str(dump_only=True, metadata={"description": "MIME-тип файла.", "example": "image/png"})
    is_avatar = fields.Bool(dump_only=True, data_key="isAvatar", metadata={"description": "Используется ли файл как аватар.", "example": True})
    download_url = fields.Method("get_download_url", dump_only=True, data_key="downloadUrl", metadata={"description": "URL для скачивания файла.", "example": "/files/b20d1b3c-0d23-4b20-9e8a-9b49c8443c49"})
    created_at = fields.DateTime(dump_only=True, data_key="createdAt", metadata={"description": "Дата создания.", "format": "date-time"})
    updated_at = fields.DateTime(dump_only=True, data_key="updatedAt", metadata={"description": "Дата обновления.", "format": "date-time"})

    def get_download_url(self, obj):
        file_id = getattr(obj, "id", None) if not isinstance(obj, dict) else obj.get("id")
        return f"/files/{file_id}" if file_id else None


class FileUploadSchema(Schema):
    file = fields.Raw(required=True, metadata={"type": "string", "format": "binary", "description": "Файл multipart/form-data."})
