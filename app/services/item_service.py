from __future__ import annotations

from flask import current_app
from mongoengine import NotUniqueError, ValidationError

from app.common.cache.cache_keys import CacheKeys
from app.common.cache.cache_service import CacheService
from app.errors import ConflictError, ForbiddenError, NotFoundError
from app.models.item import Item
from app.schemas.item import ItemListSchema, ItemSchema


class ItemService:
    @staticmethod
    def _active_query(owner_id: str | None = None):
        query = Item.objects(deleted_at=None)
        if owner_id is not None:
            query = query.filter(owner_id=str(owner_id))
        return query

    @staticmethod
    def _get_active_item(item_id: str):
        try:
            return Item.objects(id=str(item_id), deleted_at=None).first()
        except ValidationError:
            return None

    @staticmethod
    def _ensure_unique_name(name: str, owner_id: str, exclude_id: str | None = None):
        normalized = name.strip().lower()
        for item in ItemService._active_query(owner_id):
            if item.name.strip().lower() == normalized and (exclude_id is None or str(item.id) != str(exclude_id)):
                raise ConflictError("Active item with this name already exists for current user.")

    @staticmethod
    def _ensure_owner(item, user_id: str):
        if str(item.owner_id) != str(user_id):
            raise ForbiddenError("You do not have access to this item.")

    @staticmethod
    def _invalidate_item_cache(item_id: str | None = None):
        CacheService.delete_by_pattern(CacheKeys.items_list_pattern())
        if item_id is not None:
            CacheService.delete(CacheKeys.item(item_id))

    @staticmethod
    def _serialize_item(item):
        return ItemSchema().dump(item)

    @staticmethod
    def get_all(owner_id: str, page: int = 1, limit: int = 10):
        cache_key = CacheKeys.items_list(owner_id, page, limit)
        cached_result = CacheService.get(cache_key)
        if cached_result is not None:
            return cached_result
        offset = (page - 1) * limit
        query = ItemService._active_query(owner_id=owner_id).order_by("id")
        total = query.count()
        items = list(query.skip(offset).limit(limit))
        total_pages = (total + limit - 1) // limit if total else 0
        result = {"data": items, "meta": {"total": total, "page": page, "limit": limit, "total_pages": total_pages}}
        response_dto = ItemListSchema().dump(result)
        CacheService.set(cache_key, response_dto, current_app.config["CACHE_TTL_ITEMS"])
        return response_dto

    @staticmethod
    def get_by_id(item_id: str, user_id: str):
        cache_key = CacheKeys.item(item_id)
        cached_item = CacheService.get(cache_key)
        if cached_item is not None and str(cached_item.get("owner_id")) == str(user_id):
            return cached_item
        item = ItemService._get_active_item(item_id)
        if not item:
            raise NotFoundError("Item not found.")
        ItemService._ensure_owner(item, user_id)
        response_dto = ItemService._serialize_item(item)
        CacheService.set(cache_key, response_dto, current_app.config["CACHE_TTL_ITEMS"])
        return response_dto

    @staticmethod
    def create(item_data: dict, user_id: str):
        ItemService._ensure_unique_name(item_data["name"], user_id)
        try:
            item = Item(owner_id=str(user_id), **item_data).save()
        except NotUniqueError as error:
            raise ConflictError("Item conflicts with existing data.") from error
        ItemService._invalidate_item_cache(str(item.id))
        return item

    @staticmethod
    def update(item_id: str, item_data: dict, user_id: str):
        item = ItemService._get_active_item(item_id)
        if not item:
            raise NotFoundError("Item not found.")
        ItemService._ensure_owner(item, user_id)
        if "name" in item_data and item_data["name"] != item.name:
            ItemService._ensure_unique_name(item_data["name"], user_id, exclude_id=str(item.id))
        for key, value in item_data.items():
            setattr(item, key, value)
        item.save()
        ItemService._invalidate_item_cache(str(item.id))
        return item

    @staticmethod
    def soft_delete(item_id: str, user_id: str):
        item = ItemService._get_active_item(item_id)
        if not item:
            raise NotFoundError("Item not found.")
        ItemService._ensure_owner(item, user_id)
        item.soft_delete()
        ItemService._invalidate_item_cache(str(item.id))
