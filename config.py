import os
from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))


class Config:
    """Base application configuration."""

    SECRET_KEY = os.environ.get("SECRET_KEY") or "dev-apexauto-change-in-production-9f4c2a"
    DB_PATH = os.path.join(BASE_DIR, "instance", "apexauto.db")
    LEGACY_DB_PATH = os.path.join(BASE_DIR, "instance", "vehicle_service.db")
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL") or f"sqlite:///{DB_PATH}"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
    }

    # Upload settings
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
    VEHICLE_UPLOAD_FOLDER = os.path.join(UPLOAD_FOLDER, "vehicles")
    DAMAGE_UPLOAD_FOLDER = os.path.join(UPLOAD_FOLDER, "damage")
    INVOICE_FOLDER = os.path.join(UPLOAD_FOLDER, "invoices")
    MAX_CONTENT_LENGTH = 8 * 1024 * 1024  # 8 MB max upload
    ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

    # Service center capacity & billing defaults
    MAX_CONCURRENT_BOOKINGS_PER_SLOT = int(os.environ.get("MAX_BOOKINGS_PER_SLOT", 2))
    DEFAULT_TAX_RATE = float(os.environ.get("DEFAULT_TAX_RATE", 18.0))  # 18% GST/VAT

    # Optional Gemini Vision API for real AI vehicle damage analysis
    GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
    GEMINI_VISION_MODEL = os.environ.get("GEMINI_VISION_MODEL", "gemini-2.5-flash")

    # Session & CSRF security
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    WTF_CSRF_TIME_LIMIT = 3600
    SEND_FILE_MAX_AGE_DEFAULT = 3600


class TestingConfig(Config):
    """Testing configuration using isolated SQLite database."""

    TESTING = True
    WTF_CSRF_ENABLED = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
