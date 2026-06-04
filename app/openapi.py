from __future__ import annotations

import os
from typing import Any

from flask import jsonify
from flask_swagger_ui import get_swaggerui_blueprint

from apispec import APISpec
from apispec.ext.marshmallow import MarshmallowPlugin

from app.schemas.auth import AuthResponseSchema, ForgotPasswordSchema, LoginSchema, RegisterSchema, ResetPasswordSchema
from app.schemas.common import ErrorSchema, MessageSchema, PaginationMetaSchema
from app.schemas.file import FilePublicSchema, FileUploadSchema
from app.schemas.holiday import HolidayListSchema, HolidayPatchSchema, HolidaySchema
from app.schemas.item import ItemListSchema, ItemPatchSchema, ItemSchema
from app.schemas.profile import ProfileUpdateSchema
from app.schemas.user import UserSchema


SWAGGER_URL = "/api/docs"
OPENAPI_URL = "/api/openapi.json"


def _swagger_is_enabled(app) -> bool:
    app_env = (app.config.get("APP_ENV") or app.config.get("FLASK_ENV") or "").lower()
    node_env = (app.config.get("NODE_ENV") or os.getenv("NODE_ENV") or "").lower()
    if app_env == "production" or node_env == "production":
        return False
    return app_env in {"development", "local"} or node_env == "development" or app.config.get("SWAGGER_ENABLED") is True


def _json_ref(schema_name: str) -> dict[str, Any]:
    return {"$ref": f"#/components/schemas/{schema_name}"}


def _json_content(schema_name: str | None = None, example: dict | list | None = None, examples: dict | None = None) -> dict[str, Any]:
    content: dict[str, Any] = {"application/json": {}}
    if schema_name:
        content["application/json"]["schema"] = _json_ref(schema_name)
    if example is not None:
        content["application/json"]["example"] = example
    if examples is not None:
        content["application/json"]["examples"] = examples
    return content


def _request_body(schema_name: str, example: dict, required: bool = True) -> dict[str, Any]:
    return {
        "required": required,
        "content": _json_content(schema_name, example),
    }


def _response(description: str, schema_name: str | None = None, example: dict | list | None = None) -> dict[str, Any]:
    result: dict[str, Any] = {"description": description}
    if schema_name or example is not None:
        result["content"] = _json_content(schema_name, example)
    return result


def _error_response(status_code: int, title: str, message: str) -> dict:
    return _response(
        title,
        "Error",
        {"error": title, "message": message, "statusCode": status_code},
    )


def _path_param(name: str, description: str) -> dict:
    return {
        "name": name,
        "in": "path",
        "required": True,
        "description": description,
        "schema": {"type": "string", "example": "6638f1f35c3ecfbe1c2a0001"},
    }


def _uuid_path_param(name: str, description: str) -> dict:
    return {
        "name": name,
        "in": "path",
        "required": True,
        "description": description,
        "schema": {"type": "string", "format": "uuid", "example": "b20d1b3c-0d23-4b20-9e8a-9b49c8443c49"},
    }


def _multipart_file_request_body() -> dict[str, Any]:
    return {
        "required": True,
        "content": {
            "multipart/form-data": {
                "schema": {
                    "type": "object",
                    "required": ["file"],
                    "properties": {
                        "file": {"type": "string", "format": "binary"},
                    },
                }
            }
        },
    }


def _file_stream_response() -> dict[str, Any]:
    return {
        "description": "Binary file stream with Content-Type, Content-Disposition and Content-Length headers.",
        "headers": {
            "Content-Type": {"schema": {"type": "string"}},
            "Content-Disposition": {"schema": {"type": "string"}},
            "Content-Length": {"schema": {"type": "integer"}},
        },
        "content": {"application/octet-stream": {"schema": {"type": "string", "format": "binary"}}},
    }


def _pagination_params() -> list[dict]:
    return [
        {
            "name": "page",
            "in": "query",
            "required": False,
            "description": "Page number.",
            "schema": {"type": "integer", "minimum": 1, "default": 1, "example": 1},
        },
        {
            "name": "limit",
            "in": "query",
            "required": False,
            "description": "Items per page.",
            "schema": {"type": "integer", "minimum": 1, "maximum": 100, "default": 10, "example": 10},
        },
    ]


def _secured() -> list[dict]:
    return [{"CookieAuth": []}, {"BearerAuth": []}]


def _standard_errors(include_forbidden: bool = False, include_not_found: bool = False) -> dict:
    responses = {
        "400": _error_response(400, "Bad Request", "Invalid request data."),
        "401": _error_response(401, "Unauthorized", "Authentication required."),
        "500": _error_response(500, "Internal Server Error", "Unexpected server error."),
    }
    if include_forbidden:
        responses["403"] = _error_response(403, "Forbidden", "Insufficient permissions.")
    if include_not_found:
        responses["404"] = _error_response(404, "Not Found", "Resource was not found.")
    return responses


def _conflict_error(message: str = "Resource conflicts with existing data.") -> dict:
    return _error_response(409, "Conflict", message)


USER_EXAMPLE = {
    "id": "6638f1f35c3ecfbe1c2a0000",
    "email": "student@example.com",
    "phone": "+79991234567",
    "displayName": "Brandon Turner",
    "bio": "Student of web programming.",
    "avatarFileId": "b20d1b3c-0d23-4b20-9e8a-9b49c8443c49",
    "avatarUrl": "/files/b20d1b3c-0d23-4b20-9e8a-9b49c8443c49",
    "createdAt": "2026-05-01T10:15:30",
    "updatedAt": "2026-05-01T10:15:30",
}
AUTH_EXAMPLE = {"user": USER_EXAMPLE, "message": "Login successful."}
FILE_EXAMPLE = {
    "id": "b20d1b3c-0d23-4b20-9e8a-9b49c8443c49",
    "ownerId": "6638f1f35c3ecfbe1c2a0000",
    "originalName": "avatar.png",
    "size": 204800,
    "mimetype": "image/png",
    "isAvatar": False,
    "downloadUrl": "/files/b20d1b3c-0d23-4b20-9e8a-9b49c8443c49",
    "createdAt": "2026-05-01T10:15:30",
    "updatedAt": "2026-05-01T10:15:30",
}
PROFILE_UPDATE_EXAMPLE = {
    "displayName": "Brandon Turner",
    "bio": "Student of web programming.",
    "avatarFileId": "b20d1b3c-0d23-4b20-9e8a-9b49c8443c49",
}
ITEM_EXAMPLE = {
    "id": 1,
    "owner_id": 1,
    "name": "Notebook",
    "description": "Paper notes",
    "status": "active",
    "created_at": "2026-05-01T10:15:30",
    "updated_at": "2026-05-01T10:15:30",
}
HOLIDAY_EXAMPLE = {
    "id": 1,
    "owner_id": 1,
    "name": "Knowledge Day",
    "description": "University event",
    "holiday_date": "2026-09-01",
    "is_active": True,
    "created_at": "2026-05-01T10:15:30",
    "updated_at": "2026-05-01T10:15:30",
}
PAGINATION_META_EXAMPLE = {"total": 1, "page": 1, "limit": 10, "totalPages": 1}


def create_openapi_spec() -> dict:
    spec = APISpec(
        title="Lab Project API",
        version="1.0",
        openapi_version="3.0.3",
        info={"description": "Документация API для лабораторной работы №7: MongoDB, Redis, MinIO и потоковая загрузка файлов"},
        plugins=[MarshmallowPlugin()],
    )

    for name, schema in {
        "User": UserSchema,
        "Register": RegisterSchema,
        "Login": LoginSchema,
        "ForgotPassword": ForgotPasswordSchema,
        "ResetPassword": ResetPasswordSchema,
        "AuthResponse": AuthResponseSchema,
        "File": FilePublicSchema,
        "FileUpload": FileUploadSchema,
        "ProfileUpdate": ProfileUpdateSchema,
        "Message": MessageSchema,
        "Error": ErrorSchema,
        "PaginationMeta": PaginationMetaSchema,
        "Item": ItemSchema,
        "ItemPatch": ItemPatchSchema,
        "ItemList": ItemListSchema,
        "Holiday": HolidaySchema,
        "HolidayPatch": HolidayPatchSchema,
        "HolidayList": HolidayListSchema,
    }.items():
        spec.components.schema(name, schema=schema)

    spec.components.security_scheme(
        "BearerAuth",
        {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"},
    )
    spec.components.security_scheme(
        "CookieAuth",
        {
            "type": "apiKey",
            "in": "cookie",
            "name": "access_token",
            "description": "HttpOnly cookie set after POST /auth/login or POST /auth/register.",
        },
    )
    spec.components.security_scheme(
        "YandexOAuth",
        {
            "type": "oauth2",
            "flows": {
                "authorizationCode": {
                    "authorizationUrl": os.getenv("YANDEX_AUTH_URL", "https://oauth.yandex.ru/authorize"),
                    "tokenUrl": os.getenv("YANDEX_TOKEN_URL", "https://oauth.yandex.ru/token"),
                    "scopes": {},
                }
            },
        },
    )

    spec.tag({"name": "Auth", "description": "Registration, login, sessions, password reset and OAuth."})
    spec.tag({"name": "Users", "description": "Current user profile."})
    spec.tag({"name": "Files", "description": "Object storage in MinIO, file metadata and streaming downloads."})
    spec.tag({"name": "Items", "description": "Authenticated CRUD for items with soft delete."})
    spec.tag({"name": "Holidays", "description": "Authenticated CRUD for holidays with soft delete."})
    spec.tag({"name": "System", "description": "Service and health endpoints."})

    spec.path(
        path="/",
        operations={
            "get": {
                "tags": ["System"],
                "summary": "Get API index",
                "responses": {
                    "200": _response(
                        "Service metadata.",
                        example={
                            "service": "REST API",
                            "status": "ok",
                            "endpoints": {"health": "/system/health", "holidays": "/holidays/", "items": "/items", "files": "/files", "profile": "/profile"},
                        },
                    ),
                    "500": _error_response(500, "Internal Server Error", "Unexpected server error."),
                },
            }
        },
    )
    spec.path(
        path="/health",
        operations={
            "get": {
                "tags": ["System"],
                "summary": "Health check",
                "responses": {
                    "200": _response("Service is healthy.", example={"status": "ok"}),
                    "500": _error_response(500, "Internal Server Error", "Unexpected server error."),
                },
            }
        },
    )

    spec.path(
        path="/auth/register",
        operations={
            "post": {
                "tags": ["Auth"],
                "summary": "Register user",
                "requestBody": _request_body(
                    "Register",
                    {"email": "student@example.com", "phone": "+79991234567", "password": "StrongPass1"},
                ),
                "responses": {
                    "201": _response("User registered and auth cookies were set.", "AuthResponse", AUTH_EXAMPLE),
                    **_standard_errors(),
                    "409": _conflict_error("User with this email or phone already exists."),
                },
            }
        },
    )
    spec.path(
        path="/auth/login",
        operations={
            "post": {
                "tags": ["Auth"],
                "summary": "Login user",
                "description": "On success sets HttpOnly access_token and refresh_token cookies.",
                "requestBody": _request_body("Login", {"email": "student@example.com", "password": "StrongPass1"}),
                "responses": {
                    "200": _response("User logged in and auth cookies were set.", "AuthResponse", AUTH_EXAMPLE),
                    **_standard_errors(),
                },
            }
        },
    )
    spec.path(
        path="/auth/refresh",
        operations={
            "post": {
                "tags": ["Auth"],
                "summary": "Refresh auth cookies",
                "security": [{"CookieAuth": []}],
                "responses": {
                    "200": _response("Tokens refreshed.", "AuthResponse", {"user": USER_EXAMPLE, "message": "Tokens refreshed."}),
                    **_standard_errors(),
                },
            }
        },
    )
    spec.path(
        path="/auth/whoami",
        operations={
            "get": {
                "tags": ["Users"],
                "summary": "Get current user",
                "security": _secured(),
                "responses": {
                    "200": _response("Current authenticated user.", "User", USER_EXAMPLE),
                    **_standard_errors(),
                },
            }
        },
    )
    for path, summary, message in [
        ("/auth/logout", "Logout current session", "Logged out successfully."),
        ("/auth/logout-all", "Logout all sessions", "All sessions logged out successfully."),
    ]:
        spec.path(
            path=path,
            operations={
                "post": {
                    "tags": ["Auth"],
                    "summary": summary,
                    "security": _secured(),
                    "responses": {
                        "200": _response(summary, "Message", {"message": message}),
                        **_standard_errors(),
                    },
                }
            },
        )
    spec.path(
        path="/auth/forgot-password",
        operations={
            "post": {
                "tags": ["Auth"],
                "summary": "Request password reset",
                "requestBody": _request_body("ForgotPassword", {"email": "student@example.com"}),
                "responses": {
                    "200": _response(
                        "Password reset request accepted.",
                        example={
                            "message": "If the account exists, password reset instructions have been generated.",
                            "resetToken": "shown-only-in-development",
                        },
                    ),
                    **_standard_errors(),
                },
            }
        },
    )
    spec.path(
        path="/auth/reset-password",
        operations={
            "post": {
                "tags": ["Auth"],
                "summary": "Reset password",
                "requestBody": _request_body(
                    "ResetPassword",
                    {"reset_token": "reset-token-from-email", "new_password": "NewStrongPass1"},
                ),
                "responses": {
                    "200": _response("Password reset.", "Message", {"message": "Password has been reset successfully."}),
                    **_standard_errors(),
                },
            }
        },
    )
    spec.path(
        path="/auth/oauth/{provider}",
        operations={
            "get": {
                "tags": ["Auth"],
                "summary": "Start OAuth login",
                "parameters": [
                    {
                        "name": "provider",
                        "in": "path",
                        "required": True,
                        "description": "OAuth provider name.",
                        "schema": {"type": "string", "enum": ["yandex"], "example": "yandex"},
                    }
                ],
                "responses": {
                    "302": {"description": "Redirect to OAuth provider authorization page."},
                    "400": _error_response(400, "Bad Request", "Unsupported OAuth provider."),
                    "500": _error_response(500, "Internal Server Error", "Unexpected server error."),
                },
            }
        },
    )
    spec.path(
        path="/auth/oauth/{provider}/callback",
        operations={
            "get": {
                "tags": ["Auth"],
                "summary": "Handle OAuth callback",
                "parameters": [
                    {
                        "name": "provider",
                        "in": "path",
                        "required": True,
                        "description": "OAuth provider name.",
                        "schema": {"type": "string", "enum": ["yandex"], "example": "yandex"},
                    },
                    {
                        "name": "code",
                        "in": "query",
                        "required": True,
                        "description": "Authorization code from provider.",
                        "schema": {"type": "string", "example": "oauth-code"},
                    },
                    {
                        "name": "state",
                        "in": "query",
                        "required": True,
                        "description": "CSRF protection state.",
                        "schema": {"type": "string", "example": "oauth-state"},
                    },
                ],
                "responses": {
                    "302": {"description": "Redirect to frontend with auth cookies set."},
                    "401": _error_response(401, "Unauthorized", "Invalid OAuth callback."),
                    "500": _error_response(500, "Internal Server Error", "Unexpected server error."),
                },
            }
        },
    )

    spec.path(
        path="/files",
        operations={
            "post": {
                "tags": ["Files"],
                "summary": "Upload a file to MinIO",
                "description": "Accepts multipart/form-data and streams the file to MinIO without storing it in MongoDB or the app filesystem.",
                "security": _secured(),
                "requestBody": _multipart_file_request_body(),
                "responses": {
                    "201": _response("File uploaded and metadata saved.", "File", FILE_EXAMPLE),
                    **_standard_errors(include_forbidden=True),
                },
            }
        },
    )
    spec.path(
        path="/files/{file_id}",
        operations={
            "get": {
                "tags": ["Files"],
                "summary": "Download own file by UUID",
                "security": _secured(),
                "parameters": [_uuid_path_param("file_id", "File UUID.")],
                "responses": {
                    "200": _file_stream_response(),
                    **_standard_errors(include_forbidden=True, include_not_found=True),
                },
            },
            "delete": {
                "tags": ["Files"],
                "summary": "Soft delete own file and remove object from MinIO",
                "security": _secured(),
                "parameters": [_uuid_path_param("file_id", "File UUID.")],
                "responses": {
                    "204": {"description": "File metadata soft-deleted and object removed from MinIO."},
                    **_standard_errors(include_forbidden=True, include_not_found=True),
                },
            },
        },
    )
    spec.path(
        path="/profile",
        operations={
            "get": {
                "tags": ["Users"],
                "summary": "Get current profile",
                "security": _secured(),
                "responses": {
                    "200": _response("Current profile.", "User", USER_EXAMPLE),
                    **_standard_errors(),
                },
            },
            "post": {
                "tags": ["Users"],
                "summary": "Update current profile including avatarFileId",
                "security": _secured(),
                "requestBody": _request_body("ProfileUpdate", PROFILE_UPDATE_EXAMPLE),
                "responses": {
                    "200": _response("Profile updated.", "User", USER_EXAMPLE),
                    **_standard_errors(include_forbidden=True, include_not_found=True),
                },
            },
        },
    )

    _add_crud_paths(spec, "Items", "Item", "/items", "item_id", "Item", "ItemPatch", "ItemList", ITEM_EXAMPLE)
    _add_crud_paths(
        spec,
        "Holidays",
        "Holiday",
        "/holidays",
        "holiday_id",
        "Holiday",
        "HolidayPatch",
        "HolidayList",
        HOLIDAY_EXAMPLE,
    )

    return spec.to_dict()


def _add_crud_paths(
    spec: APISpec,
    tag: str,
    singular: str,
    collection_path: str,
    id_name: str,
    entity_schema: str,
    patch_schema: str,
    list_schema: str,
    entity_example: dict,
) -> None:
    list_example = {"data": [entity_example], "meta": PAGINATION_META_EXAMPLE}
    create_request = {key: value for key, value in entity_example.items() if key not in {"id", "owner_id", "created_at", "updated_at"}}
    patch_request = {key: value for key, value in create_request.items() if key in {"name", "description", "status", "holiday_date", "is_active"}}

    spec.path(
        path=collection_path,
        operations={
            "get": {
                "tags": [tag],
                "summary": f"List {tag.lower()}",
                "security": _secured(),
                "parameters": _pagination_params(),
                "responses": {
                    "200": _response(f"Paginated {tag.lower()} list.", list_schema, list_example),
                    **_standard_errors(),
                },
            },
            "post": {
                "tags": [tag],
                "summary": f"Create {singular.lower()}",
                "security": _secured(),
                "requestBody": _request_body(entity_schema, create_request),
                "responses": {
                    "201": _response(f"{singular} created.", entity_schema, entity_example),
                    **_standard_errors(include_forbidden=True),
                    "409": _conflict_error(f"{singular} conflicts with existing data."),
                },
            },
        },
    )

    spec.path(
        path=f"{collection_path}/{{{id_name}}}",
        operations={
            "get": {
                "tags": [tag],
                "summary": f"Get {singular.lower()} by id",
                "security": _secured(),
                "parameters": [_path_param(id_name, f"{singular} identifier.")],
                "responses": {
                    "200": _response(f"{singular} details.", entity_schema, entity_example),
                    **_standard_errors(include_not_found=True),
                },
            },
            "put": {
                "tags": [tag],
                "summary": f"Replace {singular.lower()}",
                "security": _secured(),
                "parameters": [_path_param(id_name, f"{singular} identifier.")],
                "requestBody": _request_body(entity_schema, create_request),
                "responses": {
                    "200": _response(f"{singular} replaced.", entity_schema, entity_example),
                    **_standard_errors(include_forbidden=True, include_not_found=True),
                    "409": _conflict_error(f"{singular} conflicts with existing data."),
                },
            },
            "patch": {
                "tags": [tag],
                "summary": f"Patch {singular.lower()}",
                "security": _secured(),
                "parameters": [_path_param(id_name, f"{singular} identifier.")],
                "requestBody": _request_body(patch_schema, patch_request, required=True),
                "responses": {
                    "200": _response(f"{singular} updated.", entity_schema, entity_example),
                    **_standard_errors(include_forbidden=True, include_not_found=True),
                    "409": _conflict_error(f"{singular} conflicts with existing data."),
                },
            },
            "delete": {
                "tags": [tag],
                "summary": f"Soft delete {singular.lower()}",
                "security": _secured(),
                "parameters": [_path_param(id_name, f"{singular} identifier.")],
                "responses": {
                    "204": {"description": f"{singular} soft deleted."},
                    **_standard_errors(include_forbidden=True, include_not_found=True),
                },
            },
        },
    )


def register_openapi(app) -> None:
    if not _swagger_is_enabled(app):
        return

    @app.get(OPENAPI_URL)
    def openapi_json():
        return jsonify(create_openapi_spec())

    swagger_ui = get_swaggerui_blueprint(
        SWAGGER_URL,
        OPENAPI_URL,
        config={
            "app_name": "Lab Project API",
            "persistAuthorization": True,
            "displayRequestDuration": True,
        },
    )
    app.register_blueprint(swagger_ui, url_prefix=SWAGGER_URL)
