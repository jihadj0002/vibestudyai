import logging
import os
import time

from django.conf import settings
from django.core.cache import cache
from django.db import connection
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_http_methods

logger = logging.getLogger(__name__)


def _check_database() -> str:
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
        cursor.fetchone()
    return connection.vendor


def _check_cache() -> str:
    cache.set("health:ping", "pong", timeout=10)
    if cache.get("health:ping") != "pong":
        raise RuntimeError("cache read-back mismatch")
    return settings.CACHES["default"]["BACKEND"].rsplit(".", 1)[-1]


def _check_broker() -> str:
    from config.celery import app as celery_app

    conn = celery_app.connection_for_read()
    try:
        conn.ensure_connection(max_retries=1, timeout=1)
    finally:
        conn.release()
    return celery_app.conf.broker_url.split("://", 1)[0] + "://"


def _check_storage() -> str:
    root = str(settings.MEDIA_ROOT)
    os.makedirs(root, exist_ok=True)
    probe = os.path.join(root, ".health_probe")
    with open(probe, "w", encoding="utf-8") as fh:
        fh.write("ok")
    os.remove(probe)
    return root


def _check_vector() -> str:
    if getattr(settings, "VECTOR_BACKEND", "sqlite_vec") != "sqlite_vec":
        raise NotImplementedError("vector check only implemented for sqlite-vec")
    import sqlite3

    import sqlite_vec

    con = sqlite3.connect(":memory:")
    try:
        con.enable_load_extension(True)
        sqlite_vec.load(con)
        con.enable_load_extension(False)
        version = con.execute("select vec_version()").fetchone()[0]
        con.execute("CREATE VIRTUAL TABLE t USING fts5(content)")
        con.execute("INSERT INTO t VALUES ('ok')")
        row = con.execute("SELECT content FROM t WHERE t MATCH 'ok'").fetchone()
        if row is None or row[0] != "ok":
            raise RuntimeError("FTS5 query returned no rows")
    finally:
        con.close()
    return f"sqlite-vec {version} + fts5"


CHECKS = {
    "database": _check_database,
    "cache": _check_cache,
    "broker": _check_broker,
    "storage": _check_storage,
    "vector": _check_vector,
}


@require_http_methods(["GET", "HEAD"])
def health_view(request):
    results = {}
    all_ok = True
    for name, check in CHECKS.items():
        start = time.perf_counter()
        try:
            detail = check()
        except NotImplementedError as exc:
            results[name] = {
                "status": "skipped",
                "detail": str(exc),
                "latency_ms": round((time.perf_counter() - start) * 1000, 2),
            }
            continue
        except Exception as exc:
            all_ok = False
            logger.warning("health check %s failed: %s", name, exc)
            results[name] = {
                "status": "error",
                "detail": str(exc),
                "latency_ms": round((time.perf_counter() - start) * 1000, 2),
            }
        else:
            results[name] = {
                "status": "ok",
                "detail": detail,
                "latency_ms": round((time.perf_counter() - start) * 1000, 2),
            }

    payload = {
        "status": "ok" if all_ok else "error",
        "env": settings.APP_ENV,
        "version": settings.APP_VERSION,
        "time": timezone.now().isoformat(),
        "checks": results,
    }
    return JsonResponse(payload, status=200 if all_ok else 503)
