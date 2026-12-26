from datetime import timedelta
from decimal import Decimal

import pytest
from django.contrib import admin
from django.contrib.auth.models import AnonymousUser
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.utils import timezone

from accounts.models import User
from ai_engine.costing import calculate_cost_usd, calculate_credits
from ai_engine.gateway import (
    AllProvidersFailed,
    Gateway,
    StreamDelta,
    StreamDone,
)
from ai_engine.keys import KeyPool, fingerprint_key
from ai_engine.models import (
    AIModel,
    AIRequest,
    GatewayConfig,
    ModelRoute,
    ModelRouteFallback,
    ProviderKey,
)
from ai_engine.providers import (
    MOCK_EMBEDDING_DIM,
    CompletionChunk,
    CompletionResult,
    EmbeddingResponse,
    ProviderAdapter,
    ProviderError,
    ProviderTimeout,
    Usage,
)
from ai_engine.routing import RoutingError, normalize_task, resolve_chain, resolve_power
from ai_engine.seeding import resolve_seed_provider, seed_gateway

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _clear_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def user():
    return User.objects.create_user(
        email="gateway@test.com", username="gateway", password="pass1234"
    )


class ScriptedAdapter(ProviderAdapter):
    requires_key = False

    def __init__(
        self,
        *,
        text="scripted reply",
        usage=None,
        chunks=None,
        error=None,
        error_for_key=None,
        error_for_model=None,
        send_usage=True,
    ):
        self.text = text
        self.usage = usage if usage is not None else Usage(prompt_tokens=100, completion_tokens=50)
        self.chunks = chunks if chunks is not None else [text]
        self.error = error
        self.error_for_key = error_for_key or {}
        self.error_for_model = error_for_model or {}
        self.send_usage = send_usage
        self.calls = []

    def _check(self, kind, kwargs):
        self.calls.append((kind, kwargs))
        key = kwargs.get("api_key", "")
        if key in self.error_for_key:
            raise self.error_for_key[key]
        model_id = kwargs.get("model_id", "")
        if model_id in self.error_for_model:
            raise self.error_for_model[model_id]
        if self.error is not None:
            raise self.error

    def complete(self, *, model_id, messages, api_key, timeout, **kwargs):
        self._check(
            "complete",
            {
                "model_id": model_id,
                "messages": messages,
                "api_key": api_key,
                "timeout": timeout,
                **kwargs,
            },
        )
        return CompletionResult(text=self.text, usage=self.usage, model=model_id)

    def stream(self, *, model_id, messages, api_key, timeout, **kwargs):
        self._check(
            "stream",
            {
                "model_id": model_id,
                "messages": messages,
                "api_key": api_key,
                "timeout": timeout,
                **kwargs,
            },
        )
        for piece in self.chunks:
            yield CompletionChunk(delta=piece, model=model_id)
        yield CompletionChunk(
            usage=self.usage if self.send_usage else None,
            model=model_id,
            done=True,
        )

    def embed(self, *, model_id, texts, api_key, timeout, **kwargs):
        self._check(
            "embed",
            {
                "model_id": model_id,
                "texts": texts,
                "api_key": api_key,
                "timeout": timeout,
                **kwargs,
            },
        )
        return EmbeddingResponse(
            vectors=[[0.25, 0.5] for _ in texts],
            usage=self.usage,
            model=model_id,
        )


def _model(
    model_id,
    *,
    provider="mock",
    input_price="1",
    output_price="2",
    cached_price=None,
    embedding_price=None,
    image_price="0",
    capabilities=None,
    enabled=True,
    service_fee=None,
):
    return AIModel.objects.create(
        model_id=model_id,
        display_name=model_id,
        provider=provider,
        capabilities=capabilities if capabilities is not None else ["text"],
        input_price_per_million=Decimal(input_price),
        output_price_per_million=Decimal(output_price),
        cached_input_price_per_million=(
            Decimal(cached_price) if cached_price is not None else None
        ),
        embedding_price_per_million=(
            Decimal(embedding_price) if embedding_price is not None else None
        ),
        image_price=Decimal(image_price),
        context_length=8192,
        enabled=enabled,
        service_fee_percent=Decimal(service_fee) if service_fee is not None else None,
    )


def _route(task, power, primary, fallbacks=None, *, timeout=30, max_tokens=None, fee=None):
    route, _ = ModelRoute.objects.update_or_create(
        task=task,
        power=power,
        defaults={
            "primary": primary,
            "timeout_seconds": timeout,
            "max_tokens": max_tokens,
            "service_fee_percent": Decimal(fee) if fee is not None else None,
        },
    )
    ModelRouteFallback.objects.filter(route=route).delete()
    for position, fallback in enumerate(fallbacks or []):
        ModelRouteFallback.objects.create(route=route, model=fallback, position=position)
    return route


@pytest.fixture
def config():
    cfg = GatewayConfig.load()
    cfg.usd_to_bdt_rate = Decimal("130")
    cfg.service_fee_percent = Decimal("10")
    cfg.save()
    return cfg


def test_seed_gateway_mock_and_openrouter_routes_are_idempotent():
    summary = seed_gateway(provider="mock")
    assert summary["provider"] == "mock"
    assert summary["models"] == 9
    assert summary["routes"] == 45
    assert ModelRoute.objects.count() == 45

    low = ModelRoute.objects.get(task="chat", power="low")
    assert low.primary.model_id == "mock/low"
    assert [entry.model.model_id for entry in low.fallback_entries.all()] == ["mock/medium"]
    vision = ModelRoute.objects.get(task="vision_ocr", power="low")
    assert vision.primary.supports("vision")
    assert GatewayConfig.load().embedding_model.model_id == "mock/embedding"

    again = seed_gateway(provider="mock")
    assert again["routes"] == 45
    assert ModelRoute.objects.count() == 45
    assert low.fallback_entries.count() == 1

    live = seed_gateway(provider="openrouter")
    assert live["provider"] == "openrouter"
    high = ModelRoute.objects.get(task="chat", power="high")
    assert high.primary.model_id == "anthropic/claude-3.5-sonnet"
    assert [entry.model.model_id for entry in high.fallback_entries.all()] == ["openai/gpt-4o"]
    embedding_route = ModelRoute.objects.get(task="embedding", power="low")
    assert [entry.model.model_id for entry in embedding_route.fallback_entries.all()] == [
        "nomic-embed-text"
    ]
    assert GatewayConfig.load().embedding_model.model_id == "openai/text-embedding-3-small"
    assert AIModel.objects.get(model_id="nomic-embed-text").provider == "ollama"


def test_seed_gateway_command_and_auto_provider(settings):
    from io import StringIO

    settings.OPENROUTER_API_KEYS = []
    out = StringIO()
    call_command("seed_gateway", "--provider", "mock", stdout=out)
    assert "Seeded AI gateway: provider=mock" in out.getvalue()
    assert resolve_seed_provider("auto") == "mock"

    settings.OPENROUTER_API_KEYS = ["sk-or-test"]
    assert resolve_seed_provider("auto") == "openrouter"
    summary = seed_gateway(provider="auto")
    assert summary["provider"] == "openrouter"
    with pytest.raises(ValueError):
        resolve_seed_provider("ollama")


def test_aimodel_capability_validation_and_supports():
    model = AIModel(model_id="test/invalid-caps", capabilities=["bogus"])
    with pytest.raises(ValidationError):
        model.full_clean()
    bad_type = AIModel(model_id="test/bad-type", capabilities="text")
    with pytest.raises(ValidationError):
        bad_type.full_clean()
    valid = _model("test/caps", capabilities=["text", "vision"])
    assert valid.supports("vision") is True
    assert valid.supports("embedding") is False
    assert str(valid) == "test/caps"


def test_route_unique_task_power_constraint():
    model = _model("test/unique-route")
    _route("chat", "low", model)
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            ModelRoute.objects.create(task="chat", power="low", primary=model)


def test_cost_calculation_with_cached_image_and_embedding_prices():
    model = _model(
        "test/cost",
        input_price="1",
        output_price="2",
        cached_price="0.5",
        image_price="0.25",
        embedding_price="0.25",
    )
    usage = Usage(
        prompt_tokens=1_000_000,
        completion_tokens=500_000,
        cached_tokens=200_000,
        image_count=2,
    )
    # 0.8 non-cached + 0.1 cached + 1.0 output + 0.5 images
    assert calculate_cost_usd(model, usage) == Decimal("2.4")
    assert calculate_cost_usd(model, Usage(prompt_tokens=2_000_000), embedding=True) == Decimal(
        "0.5"
    )
    model.embedding_price_per_million = None
    assert calculate_cost_usd(model, Usage(prompt_tokens=2_000_000), embedding=True) == Decimal(
        "2.0"
    )
    clamped = Usage(prompt_tokens=100, cached_tokens=999)
    assert calculate_cost_usd(model, clamped) == Decimal("0.00005")
    assert calculate_cost_usd(model, Usage()) == Decimal("0")


def test_credit_calculation_rate_and_fee_precedence(config):
    cost = Decimal("0.01")
    assert calculate_credits(cost, config=config) == Decimal("1.43")

    model = _model("test/credit-fee", service_fee="20")
    assert calculate_credits(cost, config=config, model=model) == Decimal("1.56")

    route = _route("chat", "low", model, fee="50")
    assert calculate_credits(cost, config=config, model=model, route=route) == Decimal("1.95")

    config.service_fee_percent = Decimal("0")
    config.save()
    assert calculate_credits(cost, config=config) == Decimal("1.30")


def test_gateway_complete_success_logs_request_and_key_counters(user, config):
    model = _model("test/chat", input_price="1", output_price="2")
    _route("chat", "low", model, timeout=17, max_tokens=42)
    adapter = ScriptedAdapter(text="Hello student")
    gateway = Gateway(adapters={"mock": adapter}, keys={"mock": ["secret-key-abcd"]})
    result = gateway.complete(
        "chat",
        [{"role": "user", "content": "Hi"}],
        power="low",
        user=user,
        temperature=0.3,
        max_tokens=64,
    )
    assert result.text == "Hello student"
    assert result.model == model
    assert result.provider == "mock"
    assert result.power == "low"
    assert result.key_index == 0
    assert result.cost_usd == Decimal("0.0002")
    assert result.credits == Decimal("0.0286")

    req = AIRequest.objects.get(pk=result.request.pk)
    assert req.user == user
    assert req.task == "chat"
    assert req.power == "low"
    assert req.provider == "mock"
    assert req.model == model
    assert req.key_index == 0
    assert req.prompt_tokens == 100
    assert req.completion_tokens == 50
    assert req.total_tokens == 150
    assert req.cost_usd == Decimal("0.0002")
    assert req.credits == Decimal("0.0286")
    assert req.status == "ok"
    assert req.error == ""
    assert req.latency_ms >= 0

    key = ProviderKey.objects.get(provider="mock", fingerprint=fingerprint_key("secret-key-abcd"))
    assert key.key_hint == "…abcd"
    assert "secret-key-abcd" not in key.key_hint
    assert key.requests == 1
    assert key.errors == 0
    assert key.spend_usd == Decimal("0.0002")
    assert key.last_used_at is not None
    assert key.is_active is True

    call = adapter.calls[0][1]
    assert call["temperature"] == 0.3
    assert call["max_tokens"] == 64
    assert call["timeout"] == 17
    assert call["messages"] == [{"role": "user", "content": "Hi"}]


def test_gateway_complete_uses_route_defaults_and_anonymous_user(config):
    model = _model("test/defaults")
    _route("chat", "low", model, timeout=11, max_tokens=77)
    adapter = ScriptedAdapter(text="defaults")
    gateway = Gateway(adapters={"mock": adapter}, keys={"mock": ["k1"]})
    result = gateway.complete(
        "chat",
        [{"role": "user", "content": "Hi"}],
        power="low",
        user=AnonymousUser(),
    )
    call = adapter.calls[0][1]
    assert call["timeout"] == 11
    assert call["max_tokens"] == 77
    assert result.request.user is None


def test_route_resolution_power_auto_fallbacks_and_disabled_models(config):
    low = _model("test/low")
    medium = _model("test/medium")
    high = _model("test/high")
    disabled = _model("test/disabled", enabled=False)
    _route("math", "low", low, [disabled, high, low])
    _route("math", "medium", medium, [high])
    _route("math", "high", high)
    plan = resolve_chain("math", power="low")
    assert [model.model_id for model in plan.models] == ["test/low", "test/high"]
    assert resolve_power(None) == "medium"
    assert resolve_power("auto", 0.1) == "low"
    assert resolve_power("auto", 0.5) == "medium"
    assert resolve_power("auto", 0.9) == "high"
    assert resolve_power("high", 0.0) == "high"
    with pytest.raises(ValueError):
        resolve_power("turbo")
    with pytest.raises(ValueError):
        normalize_task("nope")

    adapter = ScriptedAdapter(text="routed")
    gateway = Gateway(adapters={"mock": adapter}, keys={"mock": ["k1"]})
    assert gateway.complete("math", [{"role": "user", "content": "q"}], power="low").model == low
    assert gateway.complete("math", [{"role": "user", "content": "q"}], power="medium").model == (
        medium
    )
    assert gateway.complete("math", [{"role": "user", "content": "q"}], power="high").model == (
        high
    )
    auto_low = gateway.complete(
        "math", [{"role": "user", "content": "q"}], complexity=0.2, power="auto"
    )
    assert auto_low.model == low
    assert auto_low.power == "low"
    auto_medium = gateway.complete(
        "math", [{"role": "user", "content": "q"}], complexity=0.5, power="auto"
    )
    assert auto_medium.model == medium
    assert auto_medium.power == "medium"
    auto_high = gateway.complete(
        "math", [{"role": "user", "content": "q"}], complexity=0.95, power="auto"
    )
    assert auto_high.model == high
    assert auto_high.power == "high"
    default_auto = gateway.complete("math", [{"role": "user", "content": "q"}], power="auto")
    assert default_auto.model == medium


def test_route_resolution_missing_or_all_disabled_routes():
    ModelRoute.objects.filter(task="classify", power="high").delete()
    with pytest.raises(RoutingError):
        resolve_chain("classify", power="high")
    disabled_only = _model("test/only-disabled", enabled=False)
    _route("coding", "low", disabled_only)
    with pytest.raises(RoutingError):
        resolve_chain("coding", power="low")


def test_fallback_chain_after_provider_error_logs_both_attempts(user, config):
    primary = _model("test/fail-primary", provider="mock")
    fallback = _model("test/ok-fallback", provider="ollama")
    _route("chat", "low", primary, [fallback], timeout=12, max_tokens=77)
    failing = ScriptedAdapter(error=ProviderError("upstream 500", status_code=500))
    working = ScriptedAdapter(
        text="fallback reply", usage=Usage(prompt_tokens=10, completion_tokens=5)
    )
    gateway = Gateway(
        adapters={"mock": failing, "ollama": working},
        keys={"mock": ["primary-key-1111"]},
    )
    result = gateway.complete("chat", [{"role": "user", "content": "Hi"}], power="low", user=user)
    assert result.model == fallback
    assert result.provider == "ollama"
    assert result.key_index == 0
    assert result.text == "fallback reply"
    assert result.cost_usd == Decimal("0.00002")
    assert result.credits == Decimal("0.00286")

    rows = list(AIRequest.objects.order_by("id"))
    assert [(row.model.model_id, row.status) for row in rows] == [
        ("test/fail-primary", "provider_error"),
        ("test/ok-fallback", "ok"),
    ]
    assert "upstream 500" in rows[0].error
    assert rows[0].provider == "mock"
    assert rows[0].key_index == 0
    assert rows[0].cost_usd == 0
    assert rows[0].credits == 0
    assert working.calls[0][1]["timeout"] == 12
    assert working.calls[0][1]["max_tokens"] == 77

    key = ProviderKey.objects.get(provider="mock", fingerprint=fingerprint_key("primary-key-1111"))
    assert key.requests == 1
    assert key.errors == 1
    assert key.cooldown_until is None
    assert key.spend_usd == 0


def test_timeout_moves_to_fallback_without_cooling_key():
    primary = _model("test/timeout-primary")
    fallback = _model("test/timeout-fallback")
    _route("chat", "low", primary, [fallback])
    adapter = ScriptedAdapter(
        text="after timeout",
        usage=Usage(prompt_tokens=20, completion_tokens=10),
        error_for_model={primary.model_id: ProviderTimeout("slow upstream")},
    )
    gateway = Gateway(adapters={"mock": adapter}, keys={"mock": ["timeout-key"]})
    result = gateway.complete("chat", [{"role": "user", "content": "Hi"}], power="low")
    assert result.model == fallback
    assert result.text == "after timeout"
    rows = list(AIRequest.objects.order_by("id"))
    assert [row.status for row in rows] == ["timeout", "ok"]
    assert "slow upstream" in rows[0].error
    key = ProviderKey.objects.get(provider="mock", fingerprint=fingerprint_key("timeout-key"))
    assert key.errors == 1
    assert key.requests == 2
    assert key.cooldown_until is None
    assert key.spend_usd == result.cost_usd


def test_all_providers_failed_raises_with_errors():
    model = _model("test/all-fail")
    _route("chat", "low", model)
    adapter = ScriptedAdapter(error=ProviderError("boom", status_code=500))
    gateway = Gateway(adapters={"mock": adapter}, keys={"mock": ["k"]})
    with pytest.raises(AllProvidersFailed) as excinfo:
        gateway.complete("chat", [{"role": "user", "content": "Hi"}], power="low")
    assert excinfo.value.task == "chat"
    assert excinfo.value.power == "low"
    assert any("boom" in error for error in excinfo.value.errors)
    assert AIRequest.objects.filter(status="provider_error").count() == 1


def test_key_failover_on_429_cools_first_key_and_uses_next(user, config):
    model = _model("test/keyfail", input_price="1", output_price="2")
    _route("chat", "low", model)
    adapter = ScriptedAdapter(
        text="recovered",
        usage=Usage(prompt_tokens=10, completion_tokens=5),
        error_for_key={
            "bad-key-1111": ProviderError("rate limited", status_code=429, retry_after=90)
        },
    )
    gateway = Gateway(
        adapters={"mock": adapter},
        keys={"mock": ["bad-key-1111", "good-key-2222"]},
    )
    result = gateway.complete("chat", [{"role": "user", "content": "Hi"}], power="low", user=user)
    assert result.text == "recovered"
    assert result.key_index == 1
    rows = list(AIRequest.objects.order_by("id"))
    assert [(row.key_index, row.status) for row in rows] == [
        (0, "key_error"),
        (1, "ok"),
    ]
    assert "rate limited" in rows[0].error
    assert rows[0].cost_usd == 0
    assert rows[0].credits == 0

    bad = ProviderKey.objects.get(provider="mock", fingerprint=fingerprint_key("bad-key-1111"))
    good = ProviderKey.objects.get(provider="mock", fingerprint=fingerprint_key("good-key-2222"))
    assert bad.requests == 1
    assert bad.errors == 1
    assert bad.spend_usd == 0
    assert bad.cooldown_until is not None
    remaining = (bad.cooldown_until - timezone.now()).total_seconds()
    assert 80 <= remaining <= 90
    assert good.requests == 1
    assert good.errors == 0
    assert good.spend_usd == result.cost_usd


@pytest.mark.parametrize("status_code", [401, 402])
def test_auth_and_credit_key_errors_cool_down_with_configured_duration(status_code):
    model = _model(f"test/key{status_code}")
    _route("chat", "low", model)
    adapter = ScriptedAdapter(
        text="ok",
        usage=Usage(prompt_tokens=1, completion_tokens=1),
        error_for_key={
            "bad": ProviderError("key rejected", status_code=status_code),
        },
    )
    gateway = Gateway(
        adapters={"mock": adapter},
        keys={"mock": ["bad", "good"]},
        cooldown_seconds=60,
    )
    result = gateway.complete("chat", [{"role": "user", "content": "Hi"}], power="low")
    assert result.key_index == 1
    bad = ProviderKey.objects.get(provider="mock", fingerprint=fingerprint_key("bad"))
    assert bad.cooldown_until is not None
    remaining = (bad.cooldown_until - timezone.now()).total_seconds()
    assert 55 <= remaining <= 60
    rows = list(AIRequest.objects.order_by("id"))
    assert [row.status for row in rows] == ["key_error", "ok"]


def test_provider_500_moves_to_fallback_model_without_cooldown():
    primary = _model("test/500-primary")
    fallback = _model("test/500-fallback")
    _route("chat", "low", primary, [fallback])
    adapter = ScriptedAdapter(
        text="ok on fallback",
        usage=Usage(prompt_tokens=5, completion_tokens=5),
        error_for_model={primary.model_id: ProviderError("upstream 500", status_code=500)},
    )
    gateway = Gateway(adapters={"mock": adapter}, keys={"mock": ["single-key"]})
    result = gateway.complete("chat", [{"role": "user", "content": "Hi"}], power="low")
    assert result.model == fallback
    assert result.text == "ok on fallback"
    key = ProviderKey.objects.get(provider="mock", fingerprint=fingerprint_key("single-key"))
    assert key.errors == 1
    assert key.requests == 2
    assert key.cooldown_until is None
    rows = list(AIRequest.objects.order_by("id"))
    assert [(row.model.model_id, row.status) for row in rows] == [
        ("test/500-primary", "provider_error"),
        ("test/500-fallback", "ok"),
    ]


def test_key_pool_round_robin_rotates_starting_key():
    model = _model("test/round-robin")
    _route("chat", "low", model)
    adapter = ScriptedAdapter(text="ok", usage=Usage(prompt_tokens=1, completion_tokens=1))
    gateway = Gateway(
        adapters={"mock": adapter},
        keys={"mock": ["rr-key-aaaa", "rr-key-bbbb"]},
    )
    indices = [
        gateway.complete("chat", [{"role": "user", "content": str(i)}], power="low").key_index
        for i in range(3)
    ]
    assert indices == [0, 1, 0]
    first = ProviderKey.objects.get(provider="mock", fingerprint=fingerprint_key("rr-key-aaaa"))
    second = ProviderKey.objects.get(provider="mock", fingerprint=fingerprint_key("rr-key-bbbb"))
    assert first.requests == 2
    assert second.requests == 1


def test_all_keys_cooled_fails_fast_without_calling_adapter():
    model = _model("test/cooled")
    _route("chat", "low", model)
    adapter = ScriptedAdapter(
        text="recovered later",
        usage=Usage(prompt_tokens=2, completion_tokens=2),
        error=ProviderError("limited", status_code=429),
    )
    gateway = Gateway(
        adapters={"mock": adapter},
        keys={"mock": ["only-key-1234"]},
        cooldown_seconds=300,
    )
    with pytest.raises(AllProvidersFailed):
        gateway.complete("chat", [{"role": "user", "content": "first"}], power="low")
    assert len(adapter.calls) == 1
    rows_after_first = AIRequest.objects.count()

    with pytest.raises(AllProvidersFailed):
        gateway.complete("chat", [{"role": "user", "content": "second"}], power="low")
    assert len(adapter.calls) == 1
    assert AIRequest.objects.count() == rows_after_first + 1
    latest = AIRequest.objects.order_by("-id").first()
    assert latest.key_index is None
    assert "no available API key" in latest.error

    ProviderKey.objects.filter(provider="mock").update(
        cooldown_until=timezone.now() - timedelta(seconds=1)
    )
    adapter.error = None
    result = gateway.complete("chat", [{"role": "user", "content": "third"}], power="low")
    assert result.text == "recovered later"
    assert result.key_index == 0
    assert len(adapter.calls) == 2


def test_openrouter_without_keys_logs_error_and_uses_fallback(settings):
    settings.OPENROUTER_API_KEYS = []
    primary = _model("test/openrouter-primary", provider="openrouter")
    fallback = _model("test/local-fallback", provider="mock")
    _route("chat", "low", primary, [fallback])
    adapter = ScriptedAdapter(
        text="local fallback", usage=Usage(prompt_tokens=5, completion_tokens=5)
    )
    gateway = Gateway(adapters={"mock": adapter}, keys={"mock": ["fb-key"]})
    result = gateway.complete("chat", [{"role": "user", "content": "Hi"}], power="low")
    assert result.model == fallback
    assert result.text == "local fallback"
    assert result.key_index == 0
    rows = list(AIRequest.objects.order_by("id"))
    assert [row.status for row in rows] == ["provider_error", "ok"]
    assert rows[0].provider == "openrouter"
    assert rows[0].key_index is None
    assert "no available API key" in rows[0].error


def test_key_pool_sync_fingerprints_rotates_index_and_marks_stale(settings):
    pool = KeyPool("mock", keys=["sync-key-aaaa", "sync-key-bbbb"])
    slots = pool.sync()
    assert [slot.index for slot in slots] == [0, 1]
    assert [slot.secret for slot in slots] == ["sync-key-aaaa", "sync-key-bbbb"]
    rows = ProviderKey.objects.filter(
        provider="mock",
        fingerprint__in=[
            fingerprint_key("sync-key-aaaa"),
            fingerprint_key("sync-key-bbbb"),
        ],
    )
    assert rows.count() == 2
    for row in rows:
        assert row.is_active is True
        assert len(row.fingerprint) == 64
        assert row.key_hint in {"…aaaa", "…bbbb"}
        assert "sync-key" not in row.key_hint

    pool2 = KeyPool("mock", keys=["sync-key-bbbb", "sync-key-cccc"])
    slots2 = pool2.sync()
    assert [slot.index for slot in slots2] == [0, 1]
    assert [slot.secret for slot in slots2] == ["sync-key-bbbb", "sync-key-cccc"]
    assert not ProviderKey.objects.get(fingerprint=fingerprint_key("sync-key-aaaa")).is_active
    assert ProviderKey.objects.get(fingerprint=fingerprint_key("sync-key-bbbb")).is_active
    assert ProviderKey.objects.get(fingerprint=fingerprint_key("sync-key-cccc")).is_active


def test_gateway_stream_yields_deltas_and_done_and_logs_once(user, config):
    model = _model("test/stream", input_price="1", output_price="2")
    _route("chat", "low", model, max_tokens=33)
    adapter = ScriptedAdapter(
        chunks=["Hello ", "streamed ", "world"],
        usage=Usage(prompt_tokens=100, completion_tokens=300),
    )
    gateway = Gateway(adapters={"mock": adapter}, keys={"mock": ["stream-key"]})
    events = list(
        gateway.stream(
            "chat",
            [{"role": "user", "content": "Hi"}],
            power="low",
            user=user,
            temperature=0.1,
        )
    )
    deltas = [event for event in events if isinstance(event, StreamDelta)]
    done = events[-1]
    assert [delta.text for delta in deltas] == ["Hello ", "streamed ", "world"]
    assert isinstance(done, StreamDone)
    assert done.text == "Hello streamed world"
    assert done.model == model
    assert done.key_index == 0
    assert done.power == "low"
    assert done.provider == "mock"
    assert done.usage.prompt_tokens == 100
    assert done.usage.completion_tokens == 300
    assert done.cost_usd == Decimal("0.0007")
    assert done.credits == Decimal("0.1001")

    assert AIRequest.objects.count() == 1
    req = done.request
    assert req.status == "ok"
    assert req.prompt_tokens == 100
    assert req.completion_tokens == 300
    assert req.cost_usd == Decimal("0.0007")
    key = ProviderKey.objects.get(provider="mock", fingerprint=fingerprint_key("stream-key"))
    assert key.spend_usd == Decimal("0.0007")
    assert key.requests == 1
    call = adapter.calls[0][1]
    assert adapter.calls[0][0] == "stream"
    assert call["max_tokens"] == 33
    assert call["temperature"] == 0.1


def test_gateway_stream_estimates_usage_when_provider_omits_it():
    model = _model("test/stream-no-usage", input_price="1", output_price="2")
    _route("chat", "low", model)
    adapter = ScriptedAdapter(chunks=["Hello there"], send_usage=False)
    gateway = Gateway(adapters={"mock": adapter}, keys={"mock": ["k"]})
    done = list(gateway.stream("chat", [{"role": "user", "content": "Hi"}], power="low"))[-1]
    assert isinstance(done, StreamDone)
    assert done.text == "Hello there"
    assert done.usage.prompt_tokens > 0
    assert done.usage.completion_tokens > 0
    assert done.cost_usd > 0
    assert AIRequest.objects.count() == 1


def test_gateway_stream_fails_over_key_before_output():
    model = _model("test/stream-keyfail")
    _route("chat", "low", model)
    adapter = ScriptedAdapter(
        chunks=["Recovered"],
        usage=Usage(prompt_tokens=10, completion_tokens=5),
        error_for_key={"bad-stream-1111": ProviderError("401 unauthorized", status_code=401)},
    )
    gateway = Gateway(
        adapters={"mock": adapter},
        keys={"mock": ["bad-stream-1111", "good-stream-2222"]},
    )
    events = list(gateway.stream("chat", [{"role": "user", "content": "Hi"}], power="low"))
    done = events[-1]
    assert isinstance(done, StreamDone)
    assert done.key_index == 1
    assert done.text == "Recovered"
    rows = list(AIRequest.objects.order_by("id"))
    assert [row.status for row in rows] == ["key_error", "ok"]
    assert rows[0].key_index == 0
    assert rows[1].key_index == 1


def test_gateway_stream_falls_back_model_after_provider_error():
    primary = _model("test/stream-fail")
    fallback = _model("test/stream-ok")
    _route("chat", "low", primary, [fallback])
    adapter = ScriptedAdapter(
        chunks=["Fallback stream"],
        usage=Usage(prompt_tokens=5, completion_tokens=5),
        error_for_model={primary.model_id: ProviderError("500 upstream", status_code=500)},
    )
    gateway = Gateway(adapters={"mock": adapter}, keys={"mock": ["k"]})
    events = list(gateway.stream("chat", [{"role": "user", "content": "Hi"}], power="low"))
    done = events[-1]
    assert isinstance(done, StreamDone)
    assert done.model == fallback
    assert done.text == "Fallback stream"
    rows = list(AIRequest.objects.order_by("id"))
    assert [(row.model.model_id, row.status) for row in rows] == [
        ("test/stream-fail", "provider_error"),
        ("test/stream-ok", "ok"),
    ]


def test_gateway_stream_partial_failure_raises_after_delta():
    class PartialFailAdapter(ScriptedAdapter):
        def stream(self, *, model_id, messages, api_key, timeout, **kwargs):
            self.calls.append(("stream", {"model_id": model_id, "api_key": api_key}))
            yield CompletionChunk(delta="partial ", model=model_id)
            raise ProviderError("connection dropped")

    model = _model("test/partial-stream")
    fallback = _model("test/partial-fallback")
    _route("chat", "low", model, [fallback])
    adapter = PartialFailAdapter()
    gateway = Gateway(adapters={"mock": adapter}, keys={"mock": ["k"]})
    received = []
    with pytest.raises(AllProvidersFailed) as excinfo:
        for event in gateway.stream("chat", [{"role": "user", "content": "Hi"}], power="low"):
            received.append(event)
    assert received == [StreamDelta("partial ")]
    assert any("connection dropped" in error for error in excinfo.value.errors)
    assert len(adapter.calls) == 1
    rows = list(AIRequest.objects.order_by("id"))
    assert len(rows) == 1
    assert rows[0].status == "provider_error"
    assert rows[0].model == model
    assert "connection dropped" in rows[0].error


def test_gateway_embed_uses_config_model_and_logs_request(user, config):
    route_model = _model(
        "test/embed-route",
        capabilities=["embedding"],
        input_price="1",
        embedding_price="0.25",
    )
    config_model = _model(
        "test/embed-config",
        capabilities=["embedding"],
        input_price="1",
        embedding_price="0.25",
    )
    _route("embedding", "low", route_model)
    config.embedding_model = config_model
    config.save()
    adapter = ScriptedAdapter(usage=Usage(prompt_tokens=2000))
    gateway = Gateway(adapters={"mock": adapter}, keys={"mock": ["embed-key"]})
    result = gateway.embed(["Newton", "Lagrange"], user=user)
    assert result.model == config_model
    assert len(result.vectors) == 2
    assert adapter.calls[0][0] == "embed"
    assert adapter.calls[0][1]["model_id"] == "test/embed-config"
    assert adapter.calls[0][1]["texts"] == ["Newton", "Lagrange"]
    assert result.cost_usd == Decimal("0.0005")
    assert result.credits == Decimal("0.0715")

    req = AIRequest.objects.get()
    assert req.user == user
    assert req.task == "embedding"
    assert req.power == "low"
    assert req.status == "ok"
    assert req.prompt_tokens == 2000
    assert req.completion_tokens == 0
    assert req.cost_usd == Decimal("0.0005")
    assert req.credits == Decimal("0.0715")
    assert req.provider == "mock"
    assert req.key_index == 0


def test_gateway_embed_mock_is_deterministic_and_validates_input():
    model = _model(
        "test/mock-embed",
        capabilities=["embedding"],
        input_price="1",
        embedding_price="1000",
    )
    _route("embedding", "low", model)
    cfg = GatewayConfig.load()
    cfg.embedding_model = model
    cfg.save()
    gateway = Gateway()
    first = gateway.embed("hello world")
    second = gateway.embed(["hello world", "other text"])
    assert len(first.vectors) == 1
    assert len(first.vectors[0]) == MOCK_EMBEDDING_DIM
    assert first.vectors[0] == second.vectors[0]
    assert first.vectors[0] != second.vectors[1]
    assert first.model == model
    assert first.cost_usd > 0
    assert AIRequest.objects.filter(task="embedding").count() == 2
    with pytest.raises(ValueError):
        gateway.embed("")
    with pytest.raises(ValueError):
        gateway.embed([])
    with pytest.raises(ValueError):
        gateway.embed(["ok", "   "])


def test_admin_registration_and_singleton_config(config):
    for model in (
        AIModel,
        ModelRoute,
        ModelRouteFallback,
        GatewayConfig,
        ProviderKey,
        AIRequest,
    ):
        assert admin.site.is_registered(model)
    other = GatewayConfig(usd_to_bdt_rate=Decimal("150"))
    other.save()
    assert GatewayConfig.objects.count() == 1
    assert GatewayConfig.load().pk == 1
    assert GatewayConfig.load().usd_to_bdt_rate == Decimal("150")
