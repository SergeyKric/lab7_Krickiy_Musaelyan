from flask import Blueprint, g, jsonify, request

from app.auth.decorators import require_auth
from app.routes.common import get_json_payload
from app.schemas.holiday import HolidayListSchema, HolidayPaginationSchema, HolidayPatchSchema, HolidaySchema
from app.services.holiday_service import HolidayService

holiday_bp = Blueprint("holidays", __name__, url_prefix="/holidays")


@holiday_bp.route("/", methods=["GET"], strict_slashes=False)
@require_auth
def get_holidays():
    pagination = HolidayPaginationSchema().load(request.args)
    result = HolidayService.get_all(owner_id=g.current_user.id, page=pagination["page"], limit=pagination["limit"])
    return jsonify(HolidayListSchema().dump(result)), 200


@holiday_bp.route("/<holiday_id>", methods=["GET"], strict_slashes=False)
@require_auth
def get_holiday(holiday_id):
    holiday = HolidayService.get_by_id(holiday_id, g.current_user.id)
    return jsonify(HolidaySchema().dump(holiday)), 200


@holiday_bp.route("/", methods=["POST"], strict_slashes=False)
@require_auth
def create_holiday():
    data = HolidaySchema().load(get_json_payload())
    holiday = HolidayService.create(data, g.current_user.id)
    return jsonify(HolidaySchema().dump(holiday)), 201


@holiday_bp.route("/<holiday_id>", methods=["PUT"], strict_slashes=False)
@require_auth
def replace_holiday(holiday_id):
    data = HolidaySchema().load(get_json_payload())
    holiday = HolidayService.update(holiday_id, data, g.current_user.id)
    return jsonify(HolidaySchema().dump(holiday)), 200


@holiday_bp.route("/<holiday_id>", methods=["PATCH"], strict_slashes=False)
@require_auth
def patch_holiday(holiday_id):
    data = HolidayPatchSchema().load(get_json_payload())
    holiday = HolidayService.update(holiday_id, data, g.current_user.id)
    return jsonify(HolidaySchema().dump(holiday)), 200


@holiday_bp.route("/<holiday_id>", methods=["DELETE"], strict_slashes=False)
@require_auth
def delete_holiday(holiday_id):
    HolidayService.soft_delete(holiday_id, g.current_user.id)
    return "", 204