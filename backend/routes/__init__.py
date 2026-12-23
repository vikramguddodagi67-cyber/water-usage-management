"""Flask route blueprints package."""

from backend.routes.admin import admin_bp
from backend.routes.api import api_bp
from backend.routes.auth import auth_bp
from backend.routes.dashboard import dashboard_bp
from backend.routes.public import public_bp
from backend.routes.readings import readings_bp

__all__ = [
    "public_bp",
    "auth_bp",
    "dashboard_bp",
    "readings_bp",
    "admin_bp",
    "api_bp",
]
