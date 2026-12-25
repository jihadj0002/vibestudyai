"""Seed AI gateway models, routes and singleton config."""

from __future__ import annotations

from decimal import Decimal

from django.conf import settings

from .models import (
    AIModel,
    GatewayConfig,
    ModelRoute,
    ModelRouteFallback,
    Power,
    Provider,
    Task,
)

VISION_TASKS = {Task.VISION_OCR.value, Task.IMAGE_QUESTION.value}
TIERS = (Power.LOW.value, Power.MEDIUM.value, Power.HIGH.value)


def _d(value: str) -> Decimal:
    return Decimal(value)


MOCK_MODEL_SPECS = [
    {
        "model_id": "mock/low",
        "display_name": "Mock Low",
        "provider": Provider.MOCK.value,
        "capabilities": ["text", "tools"],
        "input_price_per_million": _d("0.05"),
        "output_price_per_million": _d("0.15"),
        "context_length": 8192,
    },
    {
        "model_id": "mock/medium",
        "display_name": "Mock Medium",
        "provider": Provider.MOCK.value,
        "capabilities": ["text", "vision", "tools", "long_context"],
        "input_price_per_million": _d("0.50"),
        "output_price_per_million": _d("1.50"),
        "context_length": 32768,
    },
    {
        "model_id": "mock/high",
        "display_name": "Mock High",
        "provider": Provider.MOCK.value,
        "capabilities": ["text", "vision", "tools", "long_context"],
        "input_price_per_million": _d("2.00"),
        "output_price_per_million": _d("8.00"),
        "context_length": 128000,
    },
    {
        "model_id": "mock/embedding",
        "display_name": "Mock Embedding",
        "provider": Provider.MOCK.value,
        "capabilities": ["embedding"],
        "input_price_per_million": _d("0.02"),
        "output_price_per_million": _d("0"),
        "embedding_price_per_million": _d("0.02"),
        "context_length": 8192,
    },
]

OPENROUTER_MODEL_SPECS = [
    {
        "model_id": "openai/gpt-4o-mini",
        "display_name": "GPT-4o mini",
        "provider": Provider.OPENROUTER.value,
        "capabilities": ["text", "vision", "tools", "long_context"],
        "input_price_per_million": _d("0.15"),
        "output_price_per_million": _d("0.60"),
        "cached_input_price_per_million": _d("0.075"),
        "context_length": 128000,
    },
    {
        "model_id": "openai/gpt-4o",
        "display_name": "GPT-4o",
        "provider": Provider.OPENROUTER.value,
        "capabilities": ["text", "vision", "tools", "long_context"],
        "input_price_per_million": _d("2.50"),
        "output_price_per_million": _d("10.00"),
        "cached_input_price_per_million": _d("1.25"),
        "context_length": 128000,
    },
    {
        "model_id": "anthropic/claude-3.5-sonnet",
        "display_name": "Claude 3.5 Sonnet",
        "provider": Provider.OPENROUTER.value,
        "capabilities": ["text", "vision", "tools", "long_context"],
        "input_price_per_million": _d("3.00"),
        "output_price_per_million": _d("15.00"),
        "cached_input_price_per_million": _d("0.30"),
        "context_length": 200000,
    },
    {
        "model_id": "openai/text-embedding-3-small",
        "display_name": "Text Embedding 3 Small",
        "provider": Provider.OPENROUTER.value,
        "capabilities": ["embedding"],
        "input_price_per_million": _d("0.02"),
        "output_price_per_million": _d("0"),
        "embedding_price_per_million": _d("0.02"),
        "context_length": 8191,
    },
]

OLLAMA_MODEL_SPECS = [
    {
        "model_id": "nomic-embed-text",
        "display_name": "Nomic Embed Text (Ollama)",
        "provider": Provider.OLLAMA.value,
        "capabilities": ["embedding"],
        "input_price_per_million": _d("0"),
        "output_price_per_million": _d("0"),
        "context_length": 8192,
    },
]

ALL_MODEL_SPECS = [*MOCK_MODEL_SPECS, *OPENROUTER_MODEL_SPECS, *OLLAMA_MODEL_SPECS]

LIVE_TIER_MODELS = {
    Power.LOW.value: ("openai/gpt-4o-mini", ["openai/gpt-4o"]),
    Power.MEDIUM.value: ("openai/gpt-4o", ["anthropic/claude-3.5-sonnet"]),
    Power.HIGH.value: ("anthropic/claude-3.5-sonnet", ["openai/gpt-4o"]),
}

MOCK_TIER_MODELS = {
    Power.LOW.value: ("mock/low", ["mock/medium"]),
    Power.MEDIUM.value: ("mock/medium", ["mock/high"]),
    Power.HIGH.value: ("mock/high", ["mock/medium"]),
}

MOCK_VISION_TIER_MODELS = {
    Power.LOW.value: ("mock/medium", ["mock/high"]),
    Power.MEDIUM.value: ("mock/medium", ["mock/high"]),
    Power.HIGH.value: ("mock/high", ["mock/medium"]),
}

EMBEDDING_PRIMARIES = {
    Provider.OPENROUTER.value: "openai/text-embedding-3-small",
    Provider.MOCK.value: "mock/embedding",
}


def resolve_seed_provider(provider: str = "auto") -> str:
    value = str(provider or "auto").strip().lower()
    if value == "auto":
        keys = getattr(settings, "OPENROUTER_API_KEYS", []) or []
        return Provider.OPENROUTER.value if keys else Provider.MOCK.value
    if value not in {Provider.MOCK.value, Provider.OPENROUTER.value}:
        raise ValueError(f"Unsupported seed provider: {provider}")
    return value


def chain_for(provider: str, task: str, tier: str) -> tuple[str, list[str]]:
    if task == Task.EMBEDDING.value:
        fallbacks = ["nomic-embed-text"] if provider == Provider.OPENROUTER.value else []
        return EMBEDDING_PRIMARIES[provider], fallbacks
    if provider == Provider.OPENROUTER.value:
        mapping = LIVE_TIER_MODELS
    elif task in VISION_TASKS:
        mapping = MOCK_VISION_TIER_MODELS
    else:
        mapping = MOCK_TIER_MODELS
    primary, fallbacks = mapping[tier]
    return primary, list(fallbacks)


def seed_gateway(
    *,
    provider: str = "auto",
    set_embedding: bool = True,
    model_classes=None,
) -> dict:
    if model_classes is None:
        model_classes = (AIModel, ModelRoute, ModelRouteFallback, GatewayConfig)
    a_i_model, model_route, route_fallback, gateway_config = model_classes
    chosen = resolve_seed_provider(provider)

    model_rows = {}
    for spec in ALL_MODEL_SPECS:
        defaults = {key: value for key, value in spec.items() if key != "model_id"}
        obj, _ = a_i_model.objects.update_or_create(
            model_id=spec["model_id"],
            defaults=defaults,
        )
        model_rows[spec["model_id"]] = obj

    route_count = 0
    timeout = int(getattr(settings, "AI_REQUEST_TIMEOUT_SECONDS", 60))
    for task in Task.values:
        for tier in TIERS:
            primary_id, fallback_ids = chain_for(chosen, task, tier)
            route, _ = model_route.objects.update_or_create(
                task=task,
                power=tier,
                defaults={"primary": model_rows[primary_id], "timeout_seconds": timeout},
            )
            route_fallback.objects.filter(route=route).delete()
            for position, fallback_id in enumerate(fallback_ids):
                route_fallback.objects.create(
                    route=route,
                    model=model_rows[fallback_id],
                    position=position,
                )
            route_count += 1

    embedding_primary = model_rows[EMBEDDING_PRIMARIES[chosen]]
    rate = Decimal(str(getattr(settings, "USAGE_USD_TO_BDT", "130")))
    fee = Decimal(str(getattr(settings, "SERVICE_FEE_PERCENT", "10")))
    config, _ = gateway_config.objects.get_or_create(
        pk=1,
        defaults={
            "usd_to_bdt_rate": rate,
            "service_fee_percent": fee,
            "embedding_model": embedding_primary,
        },
    )
    if set_embedding and config.embedding_model_id != embedding_primary.pk:
        config.embedding_model = embedding_primary
        config.save(update_fields=["embedding_model", "updated_at"])
    return {
        "provider": chosen,
        "models": len(model_rows),
        "routes": route_count,
        "embedding_model": embedding_primary.model_id,
    }
