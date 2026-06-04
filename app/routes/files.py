from __future__ import annotations

from urllib.parse import quote

from flask import Blueprint, Response, g, jsonify, request

from app.auth.decorators import require_auth
from app.errors import BadRequestError
from app.schemas.file import FilePublicSchema
from app.services.storage_service import StorageService

files_bp = Blueprint("files", __name__, url_prefix="/files")


@files_bp.route("/", methods=["POST"], strict_slashes=False)
@require_auth
def upload_file():
    if not request.content_type or "multipart/form-data" not in request.content_type:
        raise BadRequestError("Content-Type must be multipart/form-data.")
    file_storage = request.files.get("file")
    file_doc = StorageService.upload_file(file_storage, g.current_user.id)
    return jsonify(FilePublicSchema().dump(file_doc)), 201


@files_bp.route("/<file_id>", methods=["GET"], strict_slashes=False)
@require_auth
def download_file(file_id: str):
    meta = StorageService.get_file_metadata_for_user(file_id, g.current_user.id)
    quoted_name = quote(meta["original_name"])
    headers = {
        "Content-Type": meta["mimetype"],
        "Content-Length": str(meta["size"]),
        "Content-Disposition": f"attachment; filename*=UTF-8''{quoted_name}",
        "X-Content-Type-Options": "nosniff",
    }
    return Response(
        StorageService.iter_file_stream(meta["object_key"], meta["bucket"]),
        status=200,
        headers=headers,
        direct_passthrough=True,
    )


@files_bp.route("/<file_id>", methods=["DELETE"], strict_slashes=False)
@require_auth
def delete_file(file_id: str):
    StorageService.soft_delete_file_for_user(file_id, g.current_user.id)
    return "", 204
