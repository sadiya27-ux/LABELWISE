import os
from dotenv import load_dotenv

load_dotenv()

APP_ENV = os.getenv("APP_ENV", "development").lower()
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///food_analyzer.db")
SECRET_KEY = os.getenv("SECRET_KEY")

# Use Psycopg 3 for PostgreSQL connections.
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace(
        "postgres://", "postgresql+psycopg://", 1
    )
elif DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace(
        "postgresql://", "postgresql+psycopg://", 1
    )

# Require secure configuration in production.
if APP_ENV == "production":
    if not SECRET_KEY or len(SECRET_KEY) < 32:
        raise RuntimeError(
            "Production requires a SECRET_KEY of at least 32 characters."
        )

    if not os.getenv("DATABASE_URL"):
        raise RuntimeError(
            "Production requires a DATABASE_URL."
        )

    if not DATABASE_URL.startswith("postgresql+psycopg://"):
        raise RuntimeError(
            "Production must use a PostgreSQL database with Psycopg 3."
        )

class Config:
    CUSTOMER_HOST = "labelwise.foodlabel-app.workers.dev"
    ADMIN_HOST = "labelwise-console.foodlabel-app.workers.dev"
    SECRET_KEY = SECRET_KEY or "development-key-change-before-deployment"

    SQLALCHEMY_DATABASE_URI = DATABASE_URL
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True
    }

    # Email configuration
    MAIL_SERVER = os.getenv("MAIL_SERVER", "smtp.gmail.com")
    MAIL_PORT = int(os.getenv("MAIL_PORT", "587"))
    MAIL_USE_TLS = os.getenv("MAIL_USE_TLS", "True").lower() == "true"
    MAIL_USE_SSL = os.getenv("MAIL_USE_SSL", "False").lower() == "true"
    MAIL_USERNAME = os.getenv("MAIL_USERNAME")
    MAIL_PASSWORD = os.getenv("MAIL_PASSWORD")
    MAIL_DEFAULT_SENDER = os.getenv("MAIL_DEFAULT_SENDER")

    MAX_CONTENT_LENGTH = 10 * 1024 * 1024
    # Persistent storage configuration
    STORAGE_ROOT = os.getenv(
        "LABELWISE_STORAGE_PATH",
        os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "instance"
        )
    )

    ANALYZER_UPLOAD_FOLDER = os.path.join(
        STORAGE_ROOT,
        "uploads"
    )

    REPORT_FOLDER = os.path.join(
        STORAGE_ROOT,
        "reports"
    )

    PRODUCT_UPLOAD_FOLDER = os.path.join(
        STORAGE_ROOT,
        "product_uploads"
    )

    PRODUCT_ALLOWED_EXTENSIONS = {
        "png",
        "jpg",
        "jpeg",
        "webp"
    }
