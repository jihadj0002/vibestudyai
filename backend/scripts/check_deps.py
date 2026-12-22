"""Day 1 dependency wheel check: verify all required imports work on this Python.

Run with:  python backend/scripts/check_deps.py  (or `make check`)
Exits non-zero if any dependency is missing or fails to import.
"""

import importlib
import platform
import sqlite3
import sys

REQUIRED = [
    "django",
    "rest_framework",
    "corsheaders",
    "whitenoise",
    "dotenv",
    "uvicorn",
    "celery",
    "kombu",
    "sqlalchemy",
    "redis",
    "sqlite_vec",
    "psycopg",
    "storages",
    "boto3",
    "sentry_sdk",
    "pytest",
    "pytest_django",
    "ruff",
]


def main() -> int:
    print(f"Python: {platform.python_version()} ({sys.executable})")
    print(f"SQLite: {sqlite3.sqlite_version}")
    failed = []
    for name in REQUIRED:
        try:
            mod = importlib.import_module(name)
            version = getattr(mod, "__version__", "?")
            print(f"  ok   {name} {version}")
        except Exception as exc:
            failed.append((name, str(exc)))
            print(f"  FAIL {name}: {exc}")

    # sqlite-vec + FTS5 verification
    try:
        import sqlite_vec

        con = sqlite3.connect(":memory:")
        con.enable_load_extension(True)
        sqlite_vec.load(con)
        con.enable_load_extension(False)
        vec_version = con.execute("select vec_version()").fetchone()[0]
        con.execute("CREATE VIRTUAL TABLE t USING fts5(content)")
        con.execute("INSERT INTO t VALUES ('hello')")
        assert con.execute("SELECT content FROM t WHERE t MATCH 'hello'").fetchone() == ("hello",)
        con.close()
        print(f"  ok   sqlite-vec {vec_version} + FTS5")
    except Exception as exc:
        failed.append(("sqlite-vec/fts5", str(exc)))
        print(f"  FAIL sqlite-vec/fts5: {exc}")

    if failed:
        print(f"\n{len(failed)} check(s) failed")
        return 1
    print("\nAll dependency checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
