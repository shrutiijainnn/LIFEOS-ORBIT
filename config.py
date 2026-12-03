import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Config:
    """Portable configuration for LIFEOS ORBIT (no machine-specific paths)."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "lifeos-orbit-dev-secret-change-me")
    DATABASE_PATH = str(BASE_DIR / os.environ.get("DATABASE_PATH", "instance/lifeos.db"))
    UPLOAD_FOLDER = str(BASE_DIR / "instance" / "uploads")
    MAX_CONTENT_LENGTH = 50 * 1024 * 1024  # 50 MB max upload
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
