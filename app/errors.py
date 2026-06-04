class ApiError(Exception):
    status_code = 400
    error = "Bad Request"

    def __init__(self, details=None):
        super().__init__(details)
        self.details = details or self.error

    def to_dict(self):
        return {
            "error": self.error,
            "message": self.details,
            "details": self.details,
            "statusCode": self.status_code,
        }


class BadRequestError(ApiError):
    status_code = 400
    error = "Bad Request"


class UnauthorizedError(ApiError):
    status_code = 401
    error = "Unauthorized"


class ForbiddenError(ApiError):
    status_code = 403
    error = "Forbidden"


class NotFoundError(ApiError):
    status_code = 404
    error = "Not Found"


class ConflictError(ApiError):
    status_code = 409
    error = "Conflict"


def register_error_handlers(app):
    from flask import jsonify
    from marshmallow import ValidationError
    from werkzeug.exceptions import HTTPException

    @app.errorhandler(ApiError)
    def handle_api_error(error):
        return jsonify(error.to_dict()), error.status_code

    @app.errorhandler(ValidationError)
    def handle_validation_error(error):
        return jsonify({"error": "Bad Request", "message": "Validation failed.", "details": error.messages, "statusCode": 400}), 400

    @app.errorhandler(HTTPException)
    def handle_http_exception(error):
        return jsonify({"error": error.name, "message": error.description, "details": error.description, "statusCode": error.code}), error.code

    @app.errorhandler(Exception)
    def handle_internal_error(error):
        app.logger.exception("Unhandled application error: %s", error)
        return jsonify({"error": "Internal Server Error", "message": "Unexpected server error.", "statusCode": 500}), 500
