"""Environment-based configuration for QR-STUDIO."""

import os
import secrets
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
INSTANCE_DIR = BASE_DIR / "instance"
UPLOAD_DIR = INSTANCE_DIR / "uploads"

load_dotenv(BASE_DIR / ".env")


def _secret_key() -> str:
    """Return the app secret key, persisting a local development key when unset."""
    key = os.environ.get("SECRET_KEY", "").strip()
    if key:
        return key
    INSTANCE_DIR.mkdir(parents=True, exist_ok=True)
    key_file = INSTANCE_DIR / ".dev-secret"
    if key_file.exists():
        return key_file.read_text(encoding="utf-8").strip()
    key = secrets.token_hex(32)
    key_file.write_text(key, encoding="utf-8")
    return key


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


class Config:
    """Shared configuration."""

    APP_NAME = "QR-STUDIO"
    TAGLINE = "Create. Customize. Scan."

    SECRET_KEY = _secret_key()
    ENV_NAME = os.environ.get("APP_ENV", "development")

    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", f"sqlite:///{(INSTANCE_DIR / 'qr_studio.db').as_posix()}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}

    # Uploads
    UPLOAD_FOLDER = os.environ.get("UPLOAD_FOLDER", str(UPLOAD_DIR))
    ALLOWED_LOGO_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif"}
    MAX_LOGO_BYTES = 1024 * 1024  # 1 MiB
    MAX_LOGO_DIMENSION = 4000
    MAX_CONTENT_LENGTH = 2 * 1024 * 1024  # 2 MiB request cap

    # Optional: Browserless managed browsers (scripts/browserless_smoke.py).
    BROWSERLESS_TOKEN = os.environ.get("BROWSERLESS_TOKEN", "").strip()
    BROWSERLESS_ENDPOINT = os.environ.get(
        "BROWSERLESS_ENDPOINT", "wss://production-sfo.browserless.io/chromium/playwright"
    ).strip()

    # Public base URL used when encoding dynamic redirect links outside a request.
    BASE_URL = os.environ.get("BASE_URL", "").rstrip("/")

    AUTO_CREATE_DB = _env_bool("AUTO_CREATE_DB", True)
    DEBUG = _env_bool("FLASK_DEBUG", True)

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    WTF_CSRF_TIME_LIMIT = 60 * 60 * 4
    PAGE_SIZE = 9


class DevelopmentConfig(Config):
    DEBUG = True


class ProductionConfig(Config):
    DEBUG = False

    def __init__(self) -> None:
        if not os.environ.get("SECRET_KEY", "").strip():
            raise RuntimeError("SECRET_KEY must be set in production.")


class TestingConfig(Config):
    TESTING = True
    DEBUG = False
    WTF_CSRF_ENABLED = False
    SQLALCHEMY_DATABASE_URI = "sqlite://"
    AUTO_CREATE_DB = True
    MAX_CONTENT_LENGTH = 4 * 1024 * 1024


CONFIGS = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
}


def get_config(name: str | None = None):
    """Resolve a config class from an explicit name or the APP_ENV variable."""
    selected = (name or os.environ.get("APP_ENV") or "development").strip().lower()
    return CONFIGS.get(selected, DevelopmentConfig)
