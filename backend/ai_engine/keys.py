"""Env-backed API key pool: sync, round-robin, cooldown and counters."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.core.cache import cache
from django.db.models import F
from django.utils import timezone

from .models import Provider, ProviderKey


def fingerprint_key(secret: str) -> str:
    return hashlib.sha256(secret.encode("utf-8")).hexdigest()


def key_hint(secret: str) -> str:
    if not secret:
        return ""
    return f"…{secret[-4:]}"


@dataclass
class KeySlot:
    index: int
    secret: str
    record: ProviderKey | None = None


class KeyPool:
    """Resolves provider keys from env and persists only fingerprints/counters."""

    def __init__(
        self,
        provider: str,
        *,
        keys: list[str] | None = None,
        cooldown_seconds: int | None = None,
    ) -> None:
        self.provider = getattr(provider, "value", provider)
        self._keys_override = keys
        if cooldown_seconds is None:
            cooldown_seconds = getattr(settings, "AI_KEY_COOLDOWN_SECONDS", 300)
        self.cooldown_seconds = max(0, int(cooldown_seconds))

    def raw_keys(self) -> list[str]:
        if self._keys_override is not None:
            raw = self._keys_override
        elif self.provider == Provider.OPENROUTER:
            raw = getattr(settings, "OPENROUTER_API_KEYS", []) or []
        elif self.provider == Provider.MOCK:
            raw = getattr(settings, "MOCK_API_KEYS", []) or []
        else:
            raw = []
        keys: list[str] = []
        seen: set[str] = set()
        for item in raw:
            secret = str(item).strip() if item is not None else ""
            if not secret or secret in seen:
                continue
            seen.add(secret)
            keys.append(secret)
        return keys

    def sync(self) -> list[KeySlot]:
        keys = self.raw_keys()
        now = timezone.now()
        slots: list[KeySlot] = []
        active_fps: set[str] = set()
        for index, secret in enumerate(keys):
            fp = fingerprint_key(secret)
            active_fps.add(fp)
            record, _ = ProviderKey.objects.get_or_create(
                provider=self.provider,
                fingerprint=fp,
                defaults={
                    "key_index": index,
                    "key_hint": key_hint(secret),
                    "is_active": True,
                },
            )
            changed: list[str] = []
            hint = key_hint(secret)
            if record.key_index != index:
                record.key_index = index
                changed.append("key_index")
            if record.key_hint != hint:
                record.key_hint = hint
                changed.append("key_hint")
            if not record.is_active:
                record.is_active = True
                changed.append("is_active")
            if changed:
                record.save(update_fields=[*changed, "updated_at"])
            slots.append(KeySlot(index=index, secret=secret, record=record))
        stale = ProviderKey.objects.filter(provider=self.provider, is_active=True)
        if active_fps:
            stale = stale.exclude(fingerprint__in=active_fps)
        stale.update(is_active=False, updated_at=now)
        return slots

    def available_slots(self, *, now=None) -> list[KeySlot]:
        now = now or timezone.now()
        slots = self.sync()
        available: list[KeySlot] = []
        for slot in slots:
            record = slot.record
            if record and record.cooldown_until and record.cooldown_until > now:
                continue
            available.append(slot)
        return available

    def next_offset(self, total: int) -> int:
        total = max(int(total), 1)
        cache_key = f"ai_gateway:rr:{self.provider}"
        current = cache.get(cache_key)
        offset = 0 if current is None else (int(current) + 1) % total
        cache.set(cache_key, offset, timeout=None)
        return offset % total

    def cooldown_deadline(self, retry_after: float | None = None, *, now=None):
        now = now or timezone.now()
        seconds = self.cooldown_seconds if retry_after is None else retry_after
        return now + timedelta(seconds=max(0.0, float(seconds)))


def record_key_success(
    slot: KeySlot,
    *,
    cost_usd: Decimal = Decimal("0"),
    when=None,
) -> None:
    if slot.record is None:
        return
    now = when or timezone.now()
    ProviderKey.objects.filter(pk=slot.record.pk).update(
        requests=F("requests") + 1,
        spend_usd=F("spend_usd") + Decimal(cost_usd),
        last_used_at=now,
        cooldown_until=None,
        updated_at=now,
    )


def record_key_failure(
    slot: KeySlot,
    *,
    error: str,
    cooldown_until=None,
    when=None,
) -> None:
    if slot.record is None:
        return
    now = when or timezone.now()
    updates = {
        "requests": F("requests") + 1,
        "errors": F("errors") + 1,
        "last_used_at": now,
        "last_error": error[:1000],
        "updated_at": now,
    }
    if cooldown_until is not None:
        updates["cooldown_until"] = cooldown_until
    ProviderKey.objects.filter(pk=slot.record.pk).update(**updates)
