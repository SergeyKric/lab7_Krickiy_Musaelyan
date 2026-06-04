from marshmallow import Schema, ValidationError, fields, validates, validates_schema, validate

from app.schemas.user import UserSchema


class RegisterSchema(Schema):
    email = fields.Email(
        required=False,
        allow_none=True,
        metadata={"description": "Email used for registration.", "example": "student@example.com"},
    )
    phone = fields.Str(
        required=False,
        allow_none=True,
        validate=validate.Length(min=10, max=20),
        metadata={"description": "Phone used for registration.", "example": "+79991234567"},
    )
    password = fields.Str(
        required=True,
        load_only=True,
        validate=validate.Length(min=8, max=128),
        metadata={"description": "Password with upper/lowercase letters and a digit.", "example": "StrongPass1"},
    )

    @validates_schema
    def validate_contacts(self, data, **kwargs):
        if not data.get("email") and not data.get("phone"):
            raise ValidationError("Email or phone is required.")

    @validates("password")
    def validate_password_complexity(self, value, **kwargs):
        if not any(ch.isupper() for ch in value):
            raise ValidationError("Password must contain at least one uppercase letter.")
        if not any(ch.islower() for ch in value):
            raise ValidationError("Password must contain at least one lowercase letter.")
        if not any(ch.isdigit() for ch in value):
            raise ValidationError("Password must contain at least one digit.")


class LoginSchema(Schema):
    email = fields.Email(
        required=False,
        allow_none=True,
        metadata={"description": "User email address.", "example": "student@example.com"},
    )
    phone = fields.Str(
        required=False,
        allow_none=True,
        validate=validate.Length(min=10, max=20),
        metadata={"description": "User phone number.", "example": "+79991234567"},
    )
    password = fields.Str(
        required=True,
        load_only=True,
        metadata={"description": "User password.", "example": "StrongPass1"},
    )

    @validates_schema
    def validate_contacts(self, data, **kwargs):
        if not data.get("email") and not data.get("phone"):
            raise ValidationError("Email or phone is required.")


class ForgotPasswordSchema(Schema):
    email = fields.Email(
        required=True,
        metadata={"description": "Account email address.", "example": "student@example.com"},
    )


class ResetPasswordSchema(Schema):
    reset_token = fields.Str(
        required=True,
        metadata={"description": "Password reset token.", "example": "reset-token-from-email"},
    )
    new_password = fields.Str(
        required=True,
        load_only=True,
        validate=validate.Length(min=8, max=128),
        metadata={"description": "New password with upper/lowercase letters and a digit.", "example": "NewStrongPass1"},
    )

    @validates("new_password")
    def validate_password_complexity(self, value, **kwargs):
        if not any(ch.isupper() for ch in value):
            raise ValidationError("Password must contain at least one uppercase letter.")
        if not any(ch.islower() for ch in value):
            raise ValidationError("Password must contain at least one lowercase letter.")
        if not any(ch.isdigit() for ch in value):
            raise ValidationError("Password must contain at least one digit.")


class AuthResponseSchema(Schema):
    user = fields.Nested(UserSchema, required=True, metadata={"description": "Authenticated user."})
    message = fields.Str(required=True, metadata={"description": "Authentication result.", "example": "Login successful."})
