from __future__ import annotations

from mongoengine import ValidationError

from app.errors import ForbiddenError, NotFoundError
from app.models.holiday import Holiday


class HolidayService:
    @staticmethod
    def _active_query(owner_id: str | None = None):
        query = Holiday.objects(deleted_at=None)
        if owner_id is not None:
            query = query.filter(owner_id=str(owner_id))
        return query

    @staticmethod
    def _get_active_holiday(holiday_id: str):
        try:
            return Holiday.objects(id=str(holiday_id), deleted_at=None).first()
        except ValidationError:
            return None

    @staticmethod
    def _ensure_owner(holiday, user_id: str):
        if str(holiday.owner_id) != str(user_id):
            raise ForbiddenError("You do not have access to this holiday.")

    @staticmethod
    def get_all(owner_id: str, page: int = 1, limit: int = 10):
        offset = (page - 1) * limit
        query = HolidayService._active_query(owner_id=owner_id).order_by("id")
        total = query.count()
        items = list(query.skip(offset).limit(limit))
        total_pages = (total + limit - 1) // limit if total else 0
        return {"data": items, "meta": {"total": total, "page": page, "limit": limit, "total_pages": total_pages}}

    @staticmethod
    def get_by_id(holiday_id: str, user_id: str):
        holiday = HolidayService._get_active_holiday(holiday_id)
        if not holiday:
            raise NotFoundError("Holiday not found.")
        HolidayService._ensure_owner(holiday, user_id)
        return holiday

    @staticmethod
    def create(holiday_data: dict, user_id: str):
        return Holiday(owner_id=str(user_id), **holiday_data).save()

    @staticmethod
    def update(holiday_id: str, holiday_data: dict, user_id: str):
        holiday = HolidayService._get_active_holiday(holiday_id)
        if not holiday:
            raise NotFoundError("Holiday not found.")
        HolidayService._ensure_owner(holiday, user_id)
        for key, value in holiday_data.items():
            setattr(holiday, key, value)
        return holiday.save()

    @staticmethod
    def soft_delete(holiday_id: str, user_id: str):
        holiday = HolidayService._get_active_holiday(holiday_id)
        if not holiday:
            raise NotFoundError("Holiday not found.")
        HolidayService._ensure_owner(holiday, user_id)
        holiday.soft_delete()
