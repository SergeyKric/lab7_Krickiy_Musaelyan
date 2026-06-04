from app import models  # noqa: F401
from app.config import Config
from app.errors import register_error_handlers
from app.extensions import init_db
from app.openapi import register_openapi
from app.routes import register_blueprints


def configure_logging(app):
    import logging
    app.logger.setLevel(logging.INFO)


def register_extensions(app):
    init_db(app)


def create_app(config_object=Config):
    from flask import Flask

    app = Flask(__name__)
    app.config.from_object(config_object)

    configure_logging(app)
    register_extensions(app)
    register_blueprints(app)
    register_openapi(app)
    register_error_handlers(app)

    return app
