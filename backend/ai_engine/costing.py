"""Cost and credit calculations for gateway calls."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from .models import AIModel, GatewayConfig, ModelRoute
from .providers import Usage

MILLION = Decimal("1000000")
SIX_PLACES = Decimal("0.000001")


def quantize_money(value: Decimal | int | float | str) -> Decimal:
    return Decimal(str(value)).quantize(SIX_PLACES, rounding=ROUND_HALF_UP)


def calculate_cost_usd(
    model: AIModel,
    usage: Usage,
    *,
    embedding: bool = False,
) -> Decimal:
    prompt = max(0, int(usage.prompt_tokens))
    completion = max(0, int(usage.completion_tokens))
    cached = min(max(0, int(usage.cached_tokens)), prompt)
    images = max(0, int(usage.image_count))

    input_price = model.input_price_per_million
    if embedding and model.embedding_price_per_million is not None:
        input_price = model.embedding_price_per_million
    cached_price = (
        model.cached_input_price_per_million
        if model.cached_input_price_per_million is not None
        else input_price
    )
    non_cached = prompt - cached
    input_cost = (Decimal(non_cached) * input_price + Decimal(cached) * cached_price) / MILLION
    output_cost = Decimal(completion) * model.output_price_per_million / MILLION
    image_cost = Decimal(images) * model.image_price
    return quantize_money(input_cost + output_cost + image_cost)


def calculate_credits(
    cost_usd: Decimal,
    *,
    config: GatewayConfig | None = None,
    model: AIModel | None = None,
    route: ModelRoute | None = None,
) -> Decimal:
    cfg = config or GatewayConfig.load()
    fee = cfg.service_fee_percent
    if route is not None and route.service_fee_percent is not None:
        fee = route.service_fee_percent
    elif model is not None and model.service_fee_percent is not None:
        fee = model.service_fee_percent
    credits = (
        Decimal(cost_usd)
        * Decimal(cfg.usd_to_bdt_rate)
        * (Decimal("1") + Decimal(fee) / Decimal("100"))
    )
    return quantize_money(credits)
