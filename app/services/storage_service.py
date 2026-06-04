from __future__ import annotations

from pathlib import PurePath
from typing import BinaryIO, Iterator
from uuid import UUID, uuid4

from flask import current_app
from minio import Minio
from minio.error import S3Error
from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename

from app.common.cache.cache_keys import CacheKeys
from app.common.cache.cache_service import CacheService
from app.errors import BadRequestError, ForbiddenError, NotFoundError
from app.models.file_metadata import FileMetadata
from app.models.user import User

_MIN_MULTIPART_PART_SIZE = 5 * 1024 * 1024


class CountingLimitedStream:
    """Read-through wrapper used to upload to MinIO without buffering the whole file."""

    def __init__(self, stream: BinaryIO, max_size: int):
        self.stream = stream
        self.max_size = max_size
        self.bytes_read = 0

    def read(self, size: int = -1) -> bytes:
        chunk = self.stream.read(size)
        if chunk:
            self.bytes_read += len(chunk)
            if self.bytes_read > self.max_size:
                raise BadRequestError(f"File size exceeds limit of {self.max_size} bytes.")
        return chunk

    def readable(self) -> bool:
        return True


class StorageService:
    _client: Minio | None = None

    @classmethod
    def _get_client(cls) -> Minio:
        if cls._client is None:
            cls._client = Minio(
                current_app.config["MINIO_ENDPOINT"],
                access_key=current_app.config["MINIO_ACCESS_KEY"],
                secret_key=current_app.config["MINIO_SECRET_KEY"],
                secure=current_app.config["MINIO_USE_SSL"],
            )
        return cls._client

    @classmethod
    def _ensure_bucket(cls, bucket: str) -> None:
        client = cls._get_client()
        if not client.bucket_exists(bucket):
            client.make_bucket(bucket)

    @staticmethod
    def _validate_file(file_storage: FileStorage) -> None:
        if file_storage is None or not file_storage.filename:
            raise BadRequestError("Multipart form field 'file' is required.")

        allowed_mimetypes = current_app.config["ALLOWED_FILE_MIME_TYPES"]
        if file_storage.mimetype not in allowed_mimetypes:
            raise BadRequestError(
                f"Unsupported MIME type '{file_storage.mimetype}'. Allowed: {', '.join(allowed_mimetypes)}."
            )

        request_size = file_storage.content_length
        max_file_size = current_app.config["MAX_FILE_SIZE"]
        if request_size and request_size > max_file_size:
            raise BadRequestError(f"File size exceeds limit of {max_file_size} bytes.")

    @staticmethod
    def _build_object_key(user_id: str, filename: str) -> str:
        safe_name = secure_filename(filename) or "upload.bin"
        suffix = PurePath(safe_name).suffix.lower()
        return f"users/{user_id}/{uuid4()}{suffix}"

    @staticmethod
    def _to_uuid(file_id: str | UUID) -> UUID | None:
        try:
            return file_id if isinstance(file_id, UUID) else UUID(str(file_id))
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _serialize_internal(file_doc: FileMetadata) -> dict:
        return {
            "id": str(file_doc.id),
            "user_id": str(file_doc.user_id),
            "original_name": file_doc.original_name,
            "object_key": file_doc.object_key,
            "size": int(file_doc.size),
            "mimetype": file_doc.mimetype,
            "bucket": file_doc.bucket,
            "is_avatar": bool(file_doc.is_avatar),
            "created_at": file_doc.created_at.isoformat() if file_doc.created_at else None,
            "updated_at": file_doc.updated_at.isoformat() if file_doc.updated_at else None,
            "deleted_at": file_doc.deleted_at.isoformat() if file_doc.deleted_at else None,
        }

    @staticmethod
    def _get_active_file_doc(file_id: str | UUID) -> FileMetadata | None:
        uuid_value = StorageService._to_uuid(file_id)
        if uuid_value is None:
            return None
        return FileMetadata.objects(id=uuid_value, deleted_at=None).first()

    @staticmethod
    def _ensure_owner(meta: dict | FileMetadata, user_id: str) -> None:
        owner_id = meta.get("user_id") if isinstance(meta, dict) else meta.user_id
        if str(owner_id) != str(user_id):
            raise ForbiddenError("You do not have access to this file.")

    @classmethod
    def upload_file(cls, file_storage: FileStorage, user_id: str) -> FileMetadata:
        cls._validate_file(file_storage)

        bucket = current_app.config["MINIO_BUCKET"]
        original_name = secure_filename(file_storage.filename) or file_storage.filename
        object_key = cls._build_object_key(str(user_id), original_name)
        max_file_size = current_app.config["MAX_FILE_SIZE"]
        part_size = max(_MIN_MULTIPART_PART_SIZE, min(max_file_size, 10 * 1024 * 1024))
        stream = CountingLimitedStream(file_storage.stream, max_file_size)

        cls._ensure_bucket(bucket)
        try:
            cls._get_client().put_object(
                bucket_name=bucket,
                object_name=object_key,
                data=stream,
                length=-1,
                part_size=part_size,
                content_type=file_storage.mimetype,
                metadata={
                    "owner-id": str(user_id),
                    "original-name": original_name,
                },
            )
        except BadRequestError:
            raise
        except S3Error as error:
            raise BadRequestError(f"MinIO upload failed: {error.message}") from error

        if stream.bytes_read <= 0:
            try:
                cls._get_client().remove_object(bucket, object_key)
            except S3Error:
                current_app.logger.warning("Failed to remove empty object after validation error: %s", object_key)
            raise BadRequestError("Uploaded file is empty.")

        file_doc = FileMetadata(
            user_id=str(user_id),
            original_name=original_name,
            object_key=object_key,
            size=stream.bytes_read,
            mimetype=file_storage.mimetype,
            bucket=bucket,
        )
        try:
            file_doc.save()
        except Exception:
            try:
                cls._get_client().remove_object(bucket, object_key)
            except S3Error:
                current_app.logger.warning("Failed to remove object after DB save error: %s", object_key)
            raise
        return file_doc

    @classmethod
    def get_file_metadata_for_user(cls, file_id: str | UUID, user_id: str) -> dict:
        cache_key = CacheKeys.file_meta(str(file_id))
        cached_meta = CacheService.get(cache_key)
        if cached_meta is not None and cached_meta.get("deleted_at") is None:
            cls._ensure_owner(cached_meta, user_id)
            return cached_meta

        file_doc = cls._get_active_file_doc(file_id)
        if file_doc is None:
            raise NotFoundError("File not found.")
        cls._ensure_owner(file_doc, user_id)
        meta = cls._serialize_internal(file_doc)
        CacheService.set(cache_key, meta, current_app.config["CACHE_TTL_FILES"])
        return meta

    @classmethod
    def get_file_document_for_user(cls, file_id: str | UUID, user_id: str) -> FileMetadata:
        file_doc = cls._get_active_file_doc(file_id)
        if file_doc is None:
            raise NotFoundError("File not found.")
        cls._ensure_owner(file_doc, user_id)
        return file_doc

    @classmethod
    def get_file_stream(cls, object_key: str, bucket: str | None = None):
        bucket_name = bucket or current_app.config["MINIO_BUCKET"]
        try:
            return cls._get_client().get_object(bucket_name, object_key)
        except S3Error as error:
            raise NotFoundError("File object not found in storage.") from error

    @classmethod
    def iter_file_stream(cls, object_key: str, bucket: str | None = None, chunk_size: int = 64 * 1024) -> Iterator[bytes]:
        response = cls.get_file_stream(object_key, bucket)
        try:
            for chunk in response.stream(chunk_size):
                if chunk:
                    yield chunk
        finally:
            response.close()
            response.release_conn()

    @classmethod
    def delete_file(cls, object_key: str, bucket: str | None = None) -> None:
        bucket_name = bucket or current_app.config["MINIO_BUCKET"]
        try:
            cls._get_client().remove_object(bucket_name, object_key)
        except S3Error as error:
            current_app.logger.warning("MinIO object deletion failed for %s/%s: %s", bucket_name, object_key, error)

    @classmethod
    def file_exists(cls, object_key: str, bucket: str | None = None) -> bool:
        bucket_name = bucket or current_app.config["MINIO_BUCKET"]
        try:
            cls._get_client().stat_object(bucket_name, object_key)
            return True
        except S3Error:
            return False

    @classmethod
    def soft_delete_file_for_user(cls, file_id: str | UUID, user_id: str) -> None:
        file_doc = cls.get_file_document_for_user(file_id, user_id)
        object_key = file_doc.object_key
        bucket = file_doc.bucket
        file_doc.soft_delete()
        cls.delete_file(object_key, bucket)
        CacheService.delete(CacheKeys.file_meta(str(file_doc.id)))

        user = User.objects(id=str(user_id), deleted_at=None).first()
        if user and str(user.avatar_file_id or "") == str(file_doc.id):
            user.avatar_file_id = None
            user.save()
            CacheService.delete(CacheKeys.user_profile(str(user.id)))

    @classmethod
    def mark_avatar_usage(cls, user_id: str, new_avatar_file_id: str | UUID | None, previous_avatar_file_id: str | None = None) -> None:
        if previous_avatar_file_id and str(previous_avatar_file_id) != str(new_avatar_file_id):
            previous_file = cls._get_active_file_doc(previous_avatar_file_id)
            if previous_file and str(previous_file.user_id) == str(user_id):
                previous_file.is_avatar = False
                previous_file.save()
                CacheService.delete(CacheKeys.file_meta(str(previous_file.id)))

        if new_avatar_file_id:
            new_file = cls.get_file_document_for_user(new_avatar_file_id, user_id)
            new_file.is_avatar = True
            new_file.save()
            CacheService.delete(CacheKeys.file_meta(str(new_file.id)))
