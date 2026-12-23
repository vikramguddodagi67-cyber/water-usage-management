"""Application configuration loaded from environment variables."""

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


class Config:
    """Base configuration driven by environment variables."""

    SECRET_KEY = os.getenv("SECRET_KEY") or os.urandom(32).hex()
    DB_BACKEND = os.getenv("DB_BACKEND", "mysql").strip().lower()

    # MySQL settings (no hardcoded credentials)
    DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
    DB_PORT = int(os.getenv("DB_PORT", "3306"))
    DB_NAME = os.getenv("DB_NAME", "water_usage_db")
    DB_USER = os.getenv("DB_USER", "")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")

    # SQLite fallback path for local development without a MySQL server
    SQLITE_DB_PATH = os.getenv(
        "SQLITE_DB_PATH",
        str(BASE_DIR / "instance" / "water_usage.db"),
    )

    DEFAULT_MONTHLY_LIMIT_LITERS = float(
        os.getenv("DEFAULT_MONTHLY_LIMIT_LITERS", "3000")
    )
    ALERT_WARNING_THRESHOLD_PCT = float(
        os.getenv("ALERT_WARNING_THRESHOLD_PCT", "85")
    )

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"


class TestingConfig(Config):
    """Configuration used by automated tests."""

    TESTING = True
    SECRET_KEY = "test-session-key"
    DB_BACKEND = "sqlite"
    SQLITE_DB_PATH = ":memory:"
