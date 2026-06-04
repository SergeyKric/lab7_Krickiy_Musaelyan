from app.models.auth_token import AuthToken
from app.models.holiday import Holiday
from app.models.item import Item
from app.models.password_reset_token import PasswordResetToken
from app.models.user import User
from app.models.file_metadata import FileMetadata

from flask import Flask

from app.extensions import init_db


def create_app():
    app = Flask(__name__)

    app.config.from_object("app.config.Config")

    init_db(app)

    return app

__all__ = ["User", "AuthToken", "Item", "Holiday", "PasswordResetToken", "FileMetadata"]
