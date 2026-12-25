"""Local development settings: SQLite, sqlite-vec, FTS5, in-memory cache,
SQLAlchemy-over-SQLite Celery broker, console email.

If REDIS_URL is set and reachable, Celery and the cache use Redis instead.
"""

from .base import *  # noqa: F403
from .base import BASE_DIR, redis_available

DEBUG = True
ALLOWED_HOSTS = ["*"]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
        "OPTIONS": {
            # WAL mode + busy timeout keeps SQLite usable with a Celery worker.
            "init_command": "PRAGMA journal_mode=WAL; PRAGMA busy_timeout=5000;",
            "transaction_mode": "IMMEDIATE",
        },
        "TEST": {
            "NAME": BASE_DIR / "test_db.sqlite3",
        },
    }
}

REDIS_URL = os.environ.get("REDIS_URL")  # noqa: F405
USE_REDIS = redis_available(REDIS_URL)

if USE_REDIS:
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.redis.RedisCache",
            "LOCATION": REDIS_URL,
        }
    }
    CELERY_BROKER_URL = REDIS_URL
    CELERY_RESULT_BACKEND = REDIS_URL
else:
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "vibestudyai-local",
        }
    }
    CELERY_BROKER_URL = f"sqla+sqlite:///{BASE_DIR / 'celerydb.sqlite'}"
    CELERY_RESULT_BACKEND = "cache+memory://"

EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

CORS_ALLOW_ALL_ORIGINS = True
CSRF_TRUSTED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
]

# Local storage is the ./media folder; sqlite-vec is the vector backend.
VECTOR_BACKEND = "sqlite_vec"
SEARCH_BACKEND = "sqlite_fts5"
