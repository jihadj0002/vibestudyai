"""Failed-login lockout backed by Django's cache."""

from time import time

from django.conf import settings
from django.core.cache import cache


def _failures_key(email: str) -> str:
    return f"login:failures:{email.strip().lower()}"


def _lock_key(email: str) -> str:
    return f"login:lock:{email.strip().lower()}"


def is_locked(email: str) -> bool:
    return cache.get(_lock_key(email)) is not None


def lockout_remaining(email: str) -> int:
    expires_at = cache.get(_lock_key(email))
    if not expires_at:
        return 0
    return max(0, int(expires_at - time()))


def record_failure(email: str) -> int:
    """Record one failed login; lock the email once the limit is reached."""
    max_failures = getattr(settings, "LOGIN_MAX_FAILURES", 5)
    lockout = getattr(settings, "LOGIN_LOCKOUT_SECONDS", 900)
    window = getattr(settings, "LOGIN_FAILURE_WINDOW_SECONDS", 900)
    key = _failures_key(email)
    cache.add(key, 0, timeout=window)
    try:
        count = cache.incr(key)
    except ValueError:
        cache.set(key, 1, timeout=window)
        count = 1
    if count >= max_failures:
        cache.set(_lock_key(email), time() + lockout, timeout=lockout)
        cache.delete(key)
    return count


def reset_failures(email: str) -> None:
    cache.delete(_failures_key(email))
