from app.routes.auth import auth_bp
from app.routes.files import files_bp
from app.routes.holiday import holiday_bp
from app.routes.item import item_bp
from app.routes.profile import profile_bp
from app.routes.system import system_bp


def register_blueprints(app):
    app.register_blueprint(system_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(holiday_bp)
    app.register_blueprint(item_bp)
    app.register_blueprint(files_bp)
    app.register_blueprint(profile_bp)
