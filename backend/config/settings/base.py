"""Shared Django settings. Extended by local.py and deploy.py."""

import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

SETTINGS_DIR = Path(__file__).resolve().parent
CONFIG_DIR = SETTINGS_DIR.parent
BASE_DIR = CONFIG_DIR.parent  # backend/
REPO_ROOT = BASE_DIR.parent  # repo root

# Load .env from repo root first, then backend/ if present.
load_dotenv(REPO_ROOT / ".env")
load_dotenv(BASE_DIR / ".env")


def env_bool(name: str, default: bool = False) -> bool:
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def env_list(name: str, default: str = "") -> list[str]:
    raw = os.environ.get(name, default)
    return [item.strip() for item in raw.split(",") if item.strip()]


def redis_available(url: str | None, timeout: float = 0.5) -> bool:
    """Return True if REDIS_URL is set and reachable. Never raises."""
    if not url:
        return False
    try:
        import redis

        client = redis.Redis.from_url(url, socket_connect_timeout=timeout, socket_timeout=timeout)
        return bool(client.ping())
    except Exception:
        return False


APP_ENV = os.environ.get("APP_ENV", "local")
APP_VERSION = "0.1.0"

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "dev-insecure-secret-key-change-me")
DEBUG = env_bool("DJANGO_DEBUG", default=(APP_ENV == "local"))

ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,0.0.0.0,[::1]")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # third-party
    "corsheaders",
    "rest_framework",
    "rest_framework_simplejwt",
    "drf_spectacular",
    "rest_framework_simplejwt.token_blacklist",
    # local apps
    "core",
    "accounts",
    "student_intelligence",
    "academic",
    "knowledge",
    "documents",
    "conversations",
    "ai_engine",
    "agents",
    "academic_tools",
    "billing",
    "administration",
    "evals",
]

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "core.middleware.RequestIDMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

ASGI_APPLICATION = "config.asgi.application"
WSGI_APPLICATION = "config.wsgi.application"

AUTH_USER_MODEL = "accounts.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Dhaka"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "media/"
MEDIA_ROOT = Path(os.environ.get("MEDIA_ROOT", str(BASE_DIR / "media")))

AUTH_USER_MODEL = "accounts.User"
AUTHENTICATION_BACKENDS = [
    "accounts.auth.EmailAuthBackend",
    "django.contrib.auth.backends.ModelBackend",
]

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "accounts.auth.CookieJWTAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "anon": "30/min",
        "user": "300/min",
        "register": "5/min",
        "password_reset": "5/min",
        "google_login": "10/min",
        "refresh": "10/min",
    },
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 20,
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
}

SPECTACULAR_SETTINGS = {
    "TITLE": "VibeStudyAI API",
    "DESCRIPTION": (
        "Academic AI tutoring platform API: accounts, courses, conversations, "
        "billing, and AI gateway."
    ),
    "VERSION": APP_VERSION,
    "SERVE_INCLUDE_SCHEMA": False,
    "COMPONENT_SPLIT_REQUEST": True,
    "SWAGGER_UI_SETTINGS": {"persistAuthorization": True},
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=15),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "AUTH_TOKEN_CLASSES": ("rest_framework_simplejwt.tokens.AccessToken",),
    "TOKEN_TYPE_CLAIM": "token_type",
}

# Failed-login lockout (cache-backed, see accounts.lockout).
LOGIN_MAX_FAILURES = int(os.environ.get("LOGIN_MAX_FAILURES", "5"))
LOGIN_LOCKOUT_SECONDS = int(os.environ.get("LOGIN_LOCKOUT_SECONDS", "900"))
LOGIN_FAILURE_WINDOW_SECONDS = int(os.environ.get("LOGIN_FAILURE_WINDOW_SECONDS", "900"))

GOOGLE_OAUTH_CLIENT_ID = os.environ.get("GOOGLE_OAUTH_CLIENT_ID", "")
GOOGLE_OAUTH_CLIENT_SECRET = os.environ.get("GOOGLE_OAUTH_CLIENT_SECRET", "")

# AI gateway (Day 4). Keys live in env only; ProviderKey stores fingerprints/counters.
OPENROUTER_API_KEYS = env_list("OPENROUTER_API_KEYS")
OPENROUTER_BASE_URL = os.environ.get("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
OPENROUTER_SITE_URL = os.environ.get("OPENROUTER_SITE_URL", "")
OPENROUTER_APP_NAME = os.environ.get("OPENROUTER_APP_NAME", "VibeStudyAI")
OLLAMA_BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
EMBEDDING_MODEL = os.environ.get("EMBEDDING_MODEL", "")
MOCK_API_KEYS = env_list("MOCK_API_KEYS", "mock-key-1,mock-key-2")
USAGE_USD_TO_BDT = os.environ.get("USAGE_USD_TO_BDT", "130")
SERVICE_FEE_PERCENT = os.environ.get("SERVICE_FEE_PERCENT", "10")
AI_KEY_COOLDOWN_SECONDS = int(os.environ.get("AI_KEY_COOLDOWN_SECONDS", "300"))
AI_REQUEST_TIMEOUT_SECONDS = int(os.environ.get("AI_REQUEST_TIMEOUT_SECONDS", "60"))
# Chat streaming (Day 5). Background generation keeps running if the client drops.
CHAT_GENERATION_BACKGROUND = env_bool("CHAT_GENERATION_BACKGROUND", True)
CHAT_STREAM_TIMEOUT_SECONDS = int(os.environ.get("CHAT_STREAM_TIMEOUT_SECONDS", "300"))
CHAT_RESERVATION_MAX_TOKENS = int(os.environ.get("CHAT_RESERVATION_MAX_TOKENS", "2048"))
GUEST_CHAT_LIMIT = int(os.environ.get("GUEST_CHAT_LIMIT", "3"))

CELERY_BEAT_SCHEDULE = {
    "billing-reset-monthly-credits": {
        "task": "billing.tasks.reset_monthly_credits",
        "schedule": 60 * 60 * 24,
    },
    "heartbeat-every-minute": {
        "task": "core.tasks.heartbeat",
        "schedule": 60.0,
    },
}

# Frontend (Vite dev server) origins. On deploy Django serves the built frontend,
# but these are also needed for an optional Firebase Hosting frontend.
CORS_ALLOWED_ORIGINS = env_list(
    "CORS_ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
)
CORS_ALLOW_CREDENTIALS = True
CSRF_TRUSTED_ORIGINS = env_list(
    "CSRF_TRUSTED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
)
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = False

# Celery (broker/result backend set per environment)
CELERY_TIMEZONE = TIME_ZONE
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TASK_TRACK_STARTED = True
CELERY_TASK_ALWAYS_EAGER = env_bool("CELERY_TASK_ALWAYS_EAGER", False)
CELERY_TASK_EAGER_PROPAGATES = True

# Documents, ingestion and extraction (Days 8-9)
DOCUMENT_MAX_UPLOAD_BYTES = int(os.environ.get("DOCUMENT_MAX_UPLOAD_BYTES", 50 * 1024 * 1024))
DOCUMENT_MAX_PAGES = int(os.environ.get("DOCUMENT_MAX_PAGES", "500"))
DOCUMENT_MAX_ZIP_ENTRIES = int(os.environ.get("DOCUMENT_MAX_ZIP_ENTRIES", "5000"))
DOCUMENT_MAX_ZIP_UNCOMPRESSED_BYTES = int(
    os.environ.get("DOCUMENT_MAX_ZIP_UNCOMPRESSED_BYTES", str(300 * 1024 * 1024))
)
DOCUMENT_MAX_ZIP_RATIO = float(os.environ.get("DOCUMENT_MAX_ZIP_RATIO", "200"))
INGESTION_MAX_ATTEMPTS = int(os.environ.get("INGESTION_MAX_ATTEMPTS", "3"))
DOCUMENT_STORAGE_BACKEND = os.environ.get(
    "DOCUMENT_STORAGE_BACKEND", "local" if APP_ENV == "local" else "r2"
)
R2_ACCESS_KEY_ID = os.environ.get("R2_ACCESS_KEY_ID", "")
R2_SECRET_ACCESS_KEY = os.environ.get("R2_SECRET_ACCESS_KEY", "")
R2_BUCKET_NAME = os.environ.get("R2_BUCKET_NAME", "")
R2_ENDPOINT_URL = os.environ.get("R2_ENDPOINT_URL", "")
R2_REGION = os.environ.get("R2_REGION", "auto")
CLAMAV_HOST = os.environ.get("CLAMAV_HOST", "")
CLAMAV_PORT = int(os.environ.get("CLAMAV_PORT", "3310"))

# URL sources: SSRF-safe fetch limits.
URL_FETCH_TIMEOUT_SECONDS = float(os.environ.get("URL_FETCH_TIMEOUT_SECONDS", "15"))
URL_FETCH_MAX_BYTES = int(os.environ.get("URL_FETCH_MAX_BYTES", 5 * 1024 * 1024))
URL_FETCH_MAX_REDIRECTS = int(os.environ.get("URL_FETCH_MAX_REDIRECTS", "5"))
URL_FETCH_ALLOW_PRIVATE_HOSTS = env_bool("URL_FETCH_ALLOW_PRIVATE_HOSTS", False)
URL_FETCH_ALLOWED_PORTS = [int(port) for port in env_list("URL_FETCH_ALLOWED_PORTS", "80,443")]
URL_FETCH_USER_AGENT = os.environ.get("URL_FETCH_USER_AGENT", "VibeStudyAI-DocumentFetcher/1.0")

# OCR / extraction (Day 9). Local dev falls back to binaries installed in .venv.
TESSERACT_CMD = os.environ.get("TESSERACT_CMD", "")
if not TESSERACT_CMD:
    _venv_tesseract = REPO_ROOT / ".venv" / "bin" / "tesseract"
    TESSERACT_CMD = str(_venv_tesseract) if _venv_tesseract.exists() else "tesseract"
TESSERACT_DATA_DIR = os.environ.get("TESSERACT_DATA_DIR", "")
if not TESSERACT_DATA_DIR:
    _venv_tessdata = REPO_ROOT / ".venv" / "share" / "tessdata"
    TESSERACT_DATA_DIR = str(_venv_tessdata) if _venv_tessdata.exists() else ""
OCR_LANGUAGES = os.environ.get("OCR_LANGUAGES", "eng+ben")
OCR_LOW_CONFIDENCE_THRESHOLD = float(os.environ.get("OCR_LOW_CONFIDENCE_THRESHOLD", "0.75"))
PDF_PAGE_IMAGE_DPI = int(os.environ.get("PDF_PAGE_IMAGE_DPI", "110"))
OCR_IMAGE_DPI = int(os.environ.get("OCR_IMAGE_DPI", "200"))
VISION_ESTIMATE_PROMPT_TOKENS = int(os.environ.get("VISION_ESTIMATE_PROMPT_TOKENS", "1100"))
VISION_ESTIMATE_COMPLETION_TOKENS = int(os.environ.get("VISION_ESTIMATE_COMPLETION_TOKENS", "500"))
VISION_MAX_TOKENS = int(os.environ.get("VISION_MAX_TOKENS", "1200"))

# Structured JSON logging to stdout with a request ID on every line.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {
        "request_id": {"()": "core.logging.RequestIDFilter"},
    },
    "formatters": {
        "json": {"()": "core.logging.JsonFormatter"},
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "json",
            "filters": ["request_id"],
        },
    },
    "root": {"handlers": ["console"], "level": "INFO"},
    "loggers": {
        "django": {"handlers": ["console"], "level": "INFO", "propagate": False},
        "django.server": {"handlers": ["console"], "level": "INFO", "propagate": False},
        "django.request": {"handlers": ["console"], "level": "WARNING", "propagate": False},
        "celery": {"handlers": ["console"], "level": "INFO", "propagate": False},
        "uvicorn": {"handlers": ["console"], "level": "INFO", "propagate": False},
        "uvicorn.error": {"handlers": ["console"], "level": "INFO", "propagate": False},
        "uvicorn.access": {"handlers": ["console"], "level": "INFO", "propagate": False},
    },
}
