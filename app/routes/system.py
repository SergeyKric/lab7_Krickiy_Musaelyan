from flask import Blueprint, jsonify

system_bp = Blueprint("system", __name__, url_prefix="/system")


@system_bp.get("/health")
def health():
    return jsonify({
        "status": "ok",
        "database": "mongodb",
        "cache": "redis",
        "objectStorage": "minio",
    })
