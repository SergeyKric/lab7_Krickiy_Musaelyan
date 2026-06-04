from __future__ import annotations

from flask import current_app
from mongoengine import NotUniqueError

from app.common.cache.cache_keys import CacheKeys
from app.common.cache.cache_service import CacheService
from app.errors import ConflictError
from app.models.user import User
from app.schemas.user import UserSchema


class UserService:
    @staticmethod
    def get_active_user_by_id(user_id: str):
        return User.objects(id=str(user_id), deleted_at=None).first()

    @staticmethod
    def get_profile(user_id: str):
        cache_key = CacheKeys.user_profile(user_id)
        cached_profile = CacheService.get(cache_key)
        if cached_profile is not None:
            return cached_profile
        user = UserService.get_active_user_by_id(user_id)
        if user is None:
            return None
        profile_dto = UserSchema().dump(user)
        CacheService.set(cache_key, profile_dto, current_app.config["CACHE_TTL_PROFILE"])
        return profile_dto

    @staticmethod
    def get_by_email(email: str):
        return User.objects(email=email, deleted_at=None).first()

    @staticmethod
    def get_by_phone(phone: str):
        return User.objects(phone=phone, deleted_at=None).first()

    @staticmethod
    def get_by_yandex_id(yandex_id: str):
        return User.objects(yandex_id=yandex_id, deleted_at=None).first()

    @staticmethod
    def get_by_contact(email: str | None = None, phone: str | None = None):
        if email:
            user = UserService.get_by_email(email)
            if user:
                return user
        if phone:
            return UserService.get_by_phone(phone)
        return None

    @staticmethod
    def create(**kwargs):
        if kwargs.get("email") and UserService.get_by_email(kwargs["email"]):
            raise ConflictError("User with this email already exists.")
        if kwargs.get("phone") and UserService.get_by_phone(kwargs["phone"]):
            raise ConflictError("User with this phone already exists.")
        if kwargs.get("yandex_id") and UserService.get_by_yandex_id(kwargs["yandex_id"]):
            raise ConflictError("User with this Yandex account already exists.")
        try:
            return User(**kwargs).save()
        except NotUniqueError as error:
            raise ConflictError("User conflicts with existing data.") from error

    @staticmethod
    def update_profile(user_id: str, profile_data: dict):
        user = UserService.get_active_user_by_id(user_id)
        if user is None:
            return None

        previous_avatar_file_id = user.avatar_file_id

        if "display_name" in profile_data:
            user.display_name = profile_data["display_name"]
        if "bio" in profile_data:
            user.bio = profile_data["bio"]
        if "avatar_file_id" in profile_data:
            avatar_file_id = profile_data["avatar_file_id"]
            if avatar_file_id is None:
                user.avatar_file_id = None
            else:
                # Import here to avoid a module-level circular dependency.
                from app.services.storage_service import StorageService

                avatar_file = StorageService.get_file_document_for_user(avatar_file_id, user_id)
                allowed_mimetypes = current_app.config["ALLOWED_FILE_MIME_TYPES"]
                if avatar_file.mimetype not in allowed_mimetypes:
                    from app.errors import BadRequestError

                    raise BadRequestError("Avatar file must be an allowed image MIME type.")
                user.avatar_file_id = str(avatar_file.id)

        user.save()

        if "avatar_file_id" in profile_data:
            from app.services.storage_service import StorageService

            StorageService.mark_avatar_usage(user_id, user.avatar_file_id, previous_avatar_file_id)

        CacheService.delete(CacheKeys.user_profile(str(user.id)))
        profile_dto = UserSchema().dump(user)
        CacheService.set(CacheKeys.user_profile(str(user.id)), profile_dto, current_app.config["CACHE_TTL_PROFILE"])
        return profile_dto
