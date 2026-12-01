"""
Settings for the Flask app. Secret values come from the .env file
(never written in the code, never committed to git).
"""
import os
from datetime import timedelta
from urllib.parse import quote_plus

from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# Read .env and put its values into os.environ
load_dotenv(os.path.join(BASE_DIR, ".env"))


def env(name, default=None):
    """Read one setting from the environment. Stop with a clear message if it is missing."""
    value = os.getenv(name, default)
    if value is None or value == "":
        raise RuntimeError(f"Missing setting {name}. Add it to the .env file (see .env.example).")
    return value


def database_url():
    """Build the MySQL connection URL from the DB_* settings.
    quote_plus() makes special characters in the password (like @ and !) safe:
    without it, an @ in the password would be read as the start of the host name."""
    user = quote_plus(env("DB_USER"))
    password = quote_plus(env("DB_PASSWORD"))
    host = env("DB_HOST", "localhost")
    port = env("DB_PORT", "3306")
    name = env("DB_NAME")
    return f"mysql+pymysql://{user}:{password}@{host}:{port}/{name}?charset=utf8mb4"


class Config:
    SECRET_KEY = env("SECRET_KEY")                        # signs sessions and CSRF tokens
    DEBUG = os.getenv("FLASK_ENV") == "development"

    # Database
    SQLALCHEMY_DATABASE_URI = database_url()
    SQLALCHEMY_TRACK_MODIFICATIONS = False                # not needed, saves memory
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,     # test a connection before using it (MySQL closes idle ones)
        "pool_recycle": 280,       # replace connections older than 280 seconds
    }

    # Uploads (event banners): biggest request Flask accepts
    MAX_CONTENT_LENGTH = 3 * 1024 * 1024                  # 3 MB (banner limit is 2 MB)

    # Folders for uploaded / generated files (ignored by git, created when needed)
    BANNER_FOLDER = os.path.join(BASE_DIR, "app", "static", "uploads", "banners")
    QR_FOLDER = os.path.join(BASE_DIR, "app", "static", "qr")
    # Certificates are NOT in static/ (anyone could download them by guessing the URL);
    # they are sent only by the /certificates/<id>/download route, to their owner.
    CERTIFICATE_FOLDER = os.path.join(BASE_DIR, "instance", "certificates")

    # Login cookies
    REMEMBER_COOKIE_DURATION = timedelta(days=14)   # "Remember me" keeps you logged in 14 days
    REMEMBER_COOKIE_HTTPONLY = True                  # JavaScript cannot read the cookie
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"                  # cookie not sent from other sites' forms
