"""Day 4 gate: stream a reply through each power tier and verify key failover.

Run with:  python backend/scripts/ai_gateway_check.py  (or `make gateway-check`)
Uses mock routes when no OpenRouter keys are configured; otherwise live routes.
"""

import os
import sys
from pathlib import Path

import django

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
os.environ.setdefault("APP_ENV", "local")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", f"config.settings.{os.environ['APP_ENV']}")

django.setup()

from django.conf import settings  # noqa: E402
from django.core.cache import cache  # noqa: E402

from ai_engine.gateway import Gateway, StreamDelta, StreamDone  # noqa: E402
from ai_engine.keys import fingerprint_key  # noqa: E402
from ai_engine.models import (  # noqa: E402
    AIRequest,
    ModelRoute,
    Provider,
    ProviderKey,
    RequestStatus,
    Task,
)
from ai_engine.seeding import seed_gateway  # noqa: E402

CHAT_MESSAGES = [{"role": "user", "content": "Explain photosynthesis in one short sentence."}]
TIERS = ("low", "medium", "high")


def _low_route():
    return (
        ModelRoute.objects.select_related("primary")
        .filter(task=Task.CHAT.value, power="low")
        .first()
    )


def _ensure_routes() -> str:
    route = _low_route()
    needs_seed = route is None
    if route is not None and route.primary.provider == Provider.OPENROUTER:
        needs_seed = not getattr(settings, "OPENROUTER_API_KEYS", [])
    if needs_seed:
        summary = seed_gateway(provider="auto")
        print(
            "Seeded gateway routes: provider={provider} models={models} "
            "routes={routes} embedding_model={embedding_model}".format(**summary)
        )
        route = _low_route()
    assert route is not None, "no chat route available after seeding"
    return route.primary.provider


def _check_tiers(gateway: Gateway) -> None:
    print("Streaming a chat reply through each power tier:")
    for power in TIERS:
        pieces: list[str] = []
        done: StreamDone | None = None
        for event in gateway.stream(Task.CHAT, CHAT_MESSAGES, power=power):
            if isinstance(event, StreamDelta):
                pieces.append(event.text)
            elif isinstance(event, StreamDone):
                done = event
        text = "".join(pieces)
        assert done is not None, f"stream for power={power} ended without StreamDone"
        assert text, f"stream for power={power} produced no text"
        assert done.text == text, f"stream for power={power} text mismatch"
        assert done.usage.total_tokens > 0, f"stream for power={power} reported no usage"
        print(
            f"  {power:<6} provider={done.provider} model={done.model.model_id} "
            f"key_index={done.key_index} tokens={done.usage.total_tokens} "
            f"cost_usd={done.cost_usd} credits={done.credits} chars={len(text)}"
        )


def _check_embedding(gateway: Gateway, *, required: bool) -> None:
    try:
        result = gateway.embed("VibeStudyAI checks embeddings through the AI gateway.")
    except Exception as exc:
        if required:
            raise
        print(f"  WARN embedding unavailable on live provider chain: {exc}")
        return
    assert result.vectors, "embedding returned no vectors"
    assert all(result.vectors[0]), "embedding returned an empty vector"
    print(
        f"Embedding: provider={result.provider} model={result.model.model_id} "
        f"dim={len(result.vectors[0])} tokens={result.usage.prompt_tokens} "
        f"cost_usd={result.cost_usd} credits={result.credits}"
    )


def _check_key_failover(provider: str) -> None:
    if provider == Provider.MOCK:
        failing_key = "fail-429-gate"
        healthy_keys = list(settings.MOCK_API_KEYS) or ["mock-gate-key"]
    else:
        failing_key = "sk-or-v1-dead-gate"
        healthy_keys = list(settings.OPENROUTER_API_KEYS)
    assert healthy_keys, f"no healthy {provider} key available for failover check"

    ProviderKey.objects.filter(provider=provider, fingerprint=fingerprint_key(failing_key)).update(
        cooldown_until=None
    )
    cache.delete(f"ai_gateway:rr:{provider}")

    last_id = AIRequest.objects.order_by("-id").values_list("id", flat=True).first() or 0
    gateway = Gateway(keys={provider: [failing_key, *healthy_keys]}, cooldown_seconds=60)
    result = gateway.complete(Task.CHAT, CHAT_MESSAGES, power="low")
    assert result.provider == provider, f"expected provider={provider}, got {result.provider}"
    assert result.key_index == 1, f"expected failover to key_index=1, got {result.key_index}"

    rows = list(AIRequest.objects.filter(pk__gt=last_id).order_by("id"))
    assert [row.status for row in rows] == [
        RequestStatus.KEY_ERROR,
        RequestStatus.OK,
    ], f"unexpected failover request log: {[row.status for row in rows]}"
    assert rows[0].key_index == 0
    assert rows[0].model_id == rows[1].model_id
    print(
        f"Key failover: key 0 rejected ({rows[0].status}: {rows[0].error[:60]}), "
        f"key 1 served {result.model.model_id} on {result.provider}"
    )


def main() -> int:
    try:
        provider = _ensure_routes()
        cache.clear()
        print(f"AI gateway provider: {provider}")
        gateway = Gateway()
        _check_tiers(gateway)
        _check_embedding(gateway, required=provider == Provider.MOCK)
        _check_key_failover(provider)
    except Exception as exc:
        print(f"\nAI gateway gate FAILED: {type(exc).__name__}: {exc}")
        return 1
    print("\nAI gateway gate passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
