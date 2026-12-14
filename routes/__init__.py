from routes.main import main_bp
from routes.auth import auth_bp
from routes.customer import customer_bp
from routes.mechanic import mechanic_bp
from routes.admin import admin_bp

__all__ = ["main_bp", "auth_bp", "customer_bp", "mechanic_bp", "admin_bp"]
