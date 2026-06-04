from __future__ import annotations

from flask import Blueprint, g, jsonify

from app.auth.decorators import require_auth
from app.errors import NotFoundError
from app.routes.common import get_json_payload
from app.schemas.profile import ProfileUpdateSchema
from app.services.user_service import UserService

profile_bp = Blueprint("profile", __name__, url_prefix="/profile")


@profile_bp.route("/", methods=["GET"], strict_slashes=False)
@require_auth
def get_profile():
    profile = UserService.get_profile(g.current_user.id)
    if profile is None:
        raise NotFoundError("Profile not found.")
    return jsonify(profile), 200


@profile_bp.route("/", methods=["POST"], strict_slashes=False)
@require_auth
def update_profile():
    data = ProfileUpdateSchema().load(get_json_payload())
    profile = UserService.update_profile(g.current_user.id, data)
    if profile is None:
        raise NotFoundError("Profile not found.")
    return jsonify(profile), 200
