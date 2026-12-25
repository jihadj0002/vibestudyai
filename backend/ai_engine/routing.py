"""Model routing: task x power -> ordered primary/fallback chain."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from .models import AIModel, GatewayConfig, ModelRoute, Power, Task

TIER_VALUES = {Power.LOW.value, Power.MEDIUM.value, Power.HIGH.value}


class RoutingError(Exception):
    pass


def normalize_task(task: str) -> str:
    value = getattr(task, "value", task)
    if value not in Task.values:
        raise ValueError(f"Unknown AI task: {task}")
    return value


def resolve_power(power: str | None, complexity: float | None = None) -> str:
    """Resolve Auto to a concrete tier using optional complexity in [0, 1]."""
    value = getattr(power, "value", power) or Power.AUTO.value
    if value != Power.AUTO.value:
        if value not in TIER_VALUES:
            raise ValueError(f"Unknown AI power: {power}")
        return value
    if complexity is None:
        return Power.MEDIUM.value
    complexity = max(0.0, min(1.0, float(complexity)))
    if complexity < 0.34:
        return Power.LOW.value
    if complexity < 0.67:
        return Power.MEDIUM.value
    return Power.HIGH.value


@dataclass
class RoutePlan:
    task: str
    power: str
    route: ModelRoute
    models: list[AIModel]
    timeout_seconds: int
    max_tokens: int | None
    service_fee_percent: Decimal | None


def resolve_chain(
    task: str,
    *,
    power: str | None = Power.AUTO,
    complexity: float | None = None,
    config: GatewayConfig | None = None,
) -> RoutePlan:
    task_value = normalize_task(task)
    tier = resolve_power(power, complexity)
    route = (
        ModelRoute.objects.select_related("primary")
        .prefetch_related("fallback_entries__model")
        .filter(task=task_value, power=tier)
        .first()
    )
    if route is None:
        raise RoutingError(f"No model route configured for task={task_value} power={tier}")
    cfg = config or GatewayConfig.load()
    chain: list[AIModel] = []
    if task_value == Task.EMBEDDING.value and cfg.embedding_model_id:
        primary = AIModel.objects.filter(pk=cfg.embedding_model_id).first()
        if primary is not None:
            chain.append(primary)
    chain.append(route.primary)
    chain.extend(entry.model for entry in route.fallback_entries.all())
    models: list[AIModel] = []
    seen: set[int] = set()
    for model in chain:
        if model.pk in seen or not model.enabled:
            continue
        seen.add(model.pk)
        models.append(model)
    if not models:
        raise RoutingError(f"No enabled models in route task={task_value} power={tier}")
    return RoutePlan(
        task=task_value,
        power=tier,
        route=route,
        models=models,
        timeout_seconds=route.timeout_seconds,
        max_tokens=route.max_tokens,
        service_fee_percent=route.service_fee_percent,
    )
