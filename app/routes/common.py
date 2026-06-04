from flask import request

from app.errors import BadRequestError


def get_json_payload():
    payload = request.get_json(silent=True)
    if payload is None:
        raise BadRequestError("Request body must be valid JSON.")
    return payload
