from flask import Blueprint, g, jsonify, request

from app.auth.decorators import require_auth
from app.routes.common import get_json_payload
from app.schemas.item import ItemPaginationSchema, ItemPatchSchema, ItemSchema
from app.services.item_service import ItemService

item_bp = Blueprint("items", __name__, url_prefix="/items")


@item_bp.route("/", methods=["GET"], strict_slashes=False)
@require_auth
def get_items():
    pagination = ItemPaginationSchema().load(request.args)
    result = ItemService.get_all(owner_id=g.current_user.id, page=pagination["page"], limit=pagination["limit"])
    return jsonify(result), 200


@item_bp.route("/<item_id>", methods=["GET"], strict_slashes=False)
@require_auth
def get_item(item_id):
    item = ItemService.get_by_id(item_id, g.current_user.id)
    return jsonify(item), 200


@item_bp.route("/", methods=["POST"], strict_slashes=False)
@require_auth
def create_item():
    data = ItemSchema().load(get_json_payload())
    item = ItemService.create(data, g.current_user.id)
    return jsonify(ItemSchema().dump(item)), 201


@item_bp.route("/<item_id>", methods=["PUT"], strict_slashes=False)
@require_auth
def replace_item(item_id):
    data = ItemSchema().load(get_json_payload())
    item = ItemService.update(item_id, data, g.current_user.id)
    return jsonify(ItemSchema().dump(item)), 200


@item_bp.route("/<item_id>", methods=["PATCH"], strict_slashes=False)
@require_auth
def patch_item(item_id):
    data = ItemPatchSchema().load(get_json_payload())
    item = ItemService.update(item_id, data, g.current_user.id)
    return jsonify(ItemSchema().dump(item)), 200


@item_bp.route("/<item_id>", methods=["DELETE"], strict_slashes=False)
@require_auth
def delete_item(item_id):
    ItemService.soft_delete(item_id, g.current_user.id)
    return "", 204
