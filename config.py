import os
import secrets
from pathlib import Path

ROOT = Path(__file__).resolve().parent


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_hex(32)
    SQLALCHEMY_DATABASE_URI = (
        os.getenv("DATABASE_URL") or f"sqlite:///{ROOT / 'database.db'}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.getenv("HTTPS_ONLY") == "1"
    MAX_CONTENT_LENGTH = 512 * 1024
    # Tokens are session-bound. Long exams must survive the default one-hour cutoff.
    WTF_CSRF_TIME_LIMIT = None
