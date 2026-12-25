"""AI gateway: failover across key pool and model routes, streaming, logging."""

from __future__ import annotations

import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from .costing import calculate_cost_usd, calculate_credits
from .keys import KeyPool, KeySlot, record_key_failure, record_key_success
from .models import (
    AIModel,
    AIRequest,
    GatewayConfig,
    Power,
    RequestStatus,
    Task,
)
from .providers import (
    KEY_ERROR_STATUSES,
    CompletionChunk,
    EmbeddingResponse,
    ProviderAdapter,
    ProviderError,
    ProviderTimeout,
    Usage,
    estimate_chat_usage,
    get_adapter,
)
from .routing import RoutePlan, normalize_task, resolve_chain


class GatewayError(Exception):
    pass


class AllProvidersFailed(GatewayError):
    def __init__(self, *, task: str, power: str, errors: list[str]) -> None:
        self.task = task
        self.power = power
        self.errors = list(errors)
        message = f"All providers failed for task={task} power={power}"
        if self.errors:
            message += ": " + " | ".join(self.errors[:5])
        super().__init__(message)


@dataclass
class ChatResult:
    text: str
    model: AIModel
    usage: Usage
    cost_usd: Decimal
    credits: Decimal
    request: AIRequest
    provider: str
    key_index: int
    power: str


@dataclass
class StreamDelta:
    text: str


@dataclass
class StreamDone:
    text: str
    model: AIModel
    usage: Usage
    cost_usd: Decimal
    credits: Decimal
    request: AIRequest
    provider: str
    key_index: int
    power: str


@dataclass
class EmbedResult:
    vectors: list[list[float]]
    model: AIModel
    usage: Usage
    cost_usd: Decimal
    credits: Decimal
    request: AIRequest
    provider: str
    key_index: int
    power: str


@dataclass
class _AttemptOutcome:
    model: AIModel
    provider: str
    key_index: int
    usage: Usage
    cost_usd: Decimal
    credits: Decimal
    request: AIRequest
    text: str = ""
    vectors: list[list[float]] | None = None


InvokeFn = Callable[
    [ProviderAdapter, AIModel, str, float],
    tuple[str | None, list[list[float]] | None, Usage | None],
]


class Gateway:
    """Executes chat, streaming and embedding calls through provider adapters."""

    def __init__(
        self,
        *,
        adapters: dict[str, ProviderAdapter] | None = None,
        keys: dict[str, list[str]] | None = None,
        cooldown_seconds: int | None = None,
        config: GatewayConfig | None = None,
    ) -> None:
        self._adapters: dict[str, ProviderAdapter] = dict(adapters or {})
        self._key_overrides: dict[str, list[str]] = dict(keys or {})
        self._cooldown_seconds = cooldown_seconds
        self._config = config

    def _config_for(self) -> GatewayConfig:
        return self._config or GatewayConfig.load()

    def _adapter_for(self, provider: str) -> ProviderAdapter:
        key = getattr(provider, "value", provider)
        if key in self._adapters:
            return self._adapters[key]
        adapter = get_adapter(key)
        self._adapters[key] = adapter
        return adapter

    def _pool_for(self, provider: str) -> KeyPool:
        key = getattr(provider, "value", provider)
        keys = self._key_overrides[key] if key in self._key_overrides else None
        return KeyPool(key, keys=keys, cooldown_seconds=self._cooldown_seconds)

    def _slots_for(self, adapter: ProviderAdapter, pool: KeyPool) -> list[KeySlot]:
        slots = pool.available_slots()
        if slots:
            return slots
        if not adapter.requires_key and not pool.raw_keys():
            return [KeySlot(index=0, secret="", record=None)]
        return []

    @staticmethod
    def _elapsed_ms(started: float) -> int:
        return max(0, int((time.monotonic() - started) * 1000))

    def _record(
        self,
        *,
        task: str,
        power: str,
        model: AIModel,
        provider: str,
        user=None,
        key_index: int | None = None,
        status: str = RequestStatus.OK,
        error: str = "",
        usage: Usage | None = None,
        cost_usd: Decimal = Decimal("0"),
        credits: Decimal = Decimal("0"),
        latency_ms: int = 0,
    ) -> AIRequest:
        usage = usage or Usage()
        account = user if getattr(user, "is_authenticated", False) else None
        return AIRequest.objects.create(
            user=account,
            task=task,
            power=power,
            provider=provider,
            model=model,
            key_index=key_index,
            prompt_tokens=usage.prompt_tokens,
            completion_tokens=usage.completion_tokens,
            cached_tokens=usage.cached_tokens,
            image_count=usage.image_count,
            cost_usd=cost_usd,
            credits=credits,
            latency_ms=latency_ms,
            status=status,
            error=error[:2000] if error else "",
        )

    def _call_model(
        self,
        *,
        task: str,
        plan: RoutePlan,
        cfg: GatewayConfig,
        user,
        invoke: InvokeFn,
    ) -> _AttemptOutcome:
        errors: list[str] = []
        for model in plan.models:
            provider = getattr(model.provider, "value", model.provider)
            try:
                adapter = self._adapter_for(provider)
            except Exception as exc:
                message = f"adapter unavailable for provider {provider}: {exc}"
                errors.append(f"{model.model_id}: {message}")
                self._record(
                    task=task,
                    power=plan.power,
                    model=model,
                    provider=provider,
                    user=user,
                    status=RequestStatus.PROVIDER_ERROR,
                    error=message,
                )
                continue
            pool = self._pool_for(provider)
            slots = self._slots_for(adapter, pool)
            if not slots:
                message = f"no available API key for provider {provider}"
                errors.append(f"{model.model_id}: {message}")
                self._record(
                    task=task,
                    power=plan.power,
                    model=model,
                    provider=provider,
                    user=user,
                    status=RequestStatus.PROVIDER_ERROR,
                    error=message,
                )
                continue
            offset = pool.next_offset(len(slots))
            ordered = slots[offset:] + slots[:offset]
            for slot in ordered:
                started = time.monotonic()
                try:
                    text, vectors, usage = invoke(adapter, model, slot.secret, plan.timeout_seconds)
                except ProviderTimeout as exc:
                    latency = self._elapsed_ms(started)
                    record_key_failure(slot, error=str(exc))
                    self._record(
                        task=task,
                        power=plan.power,
                        model=model,
                        provider=provider,
                        user=user,
                        key_index=slot.index,
                        status=RequestStatus.TIMEOUT,
                        error=str(exc),
                        latency_ms=latency,
                    )
                    errors.append(f"{model.model_id}[key {slot.index}]: {exc}")
                    break
                except ProviderError as exc:
                    latency = self._elapsed_ms(started)
                    key_error = exc.status_code in KEY_ERROR_STATUSES
                    cooldown_until = pool.cooldown_deadline(exc.retry_after) if key_error else None
                    record_key_failure(slot, error=str(exc), cooldown_until=cooldown_until)
                    self._record(
                        task=task,
                        power=plan.power,
                        model=model,
                        provider=provider,
                        user=user,
                        key_index=slot.index,
                        status=(
                            RequestStatus.KEY_ERROR if key_error else RequestStatus.PROVIDER_ERROR
                        ),
                        error=str(exc),
                        latency_ms=latency,
                    )
                    errors.append(f"{model.model_id}[key {slot.index}]: {exc}")
                    if key_error:
                        continue
                    break
                except Exception as exc:
                    latency = self._elapsed_ms(started)
                    detail = f"{type(exc).__name__}: {exc}"
                    record_key_failure(slot, error=detail)
                    self._record(
                        task=task,
                        power=plan.power,
                        model=model,
                        provider=provider,
                        user=user,
                        key_index=slot.index,
                        status=RequestStatus.PROVIDER_ERROR,
                        error=detail,
                        latency_ms=latency,
                    )
                    errors.append(f"{model.model_id}[key {slot.index}]: {detail}")
                    break

                usage = usage or Usage()
                cost = calculate_cost_usd(
                    model,
                    usage,
                    embedding=task == Task.EMBEDDING.value,
                )
                credits = calculate_credits(
                    cost,
                    config=cfg,
                    model=model,
                    route=plan.route,
                )
                latency = self._elapsed_ms(started)
                request = self._record(
                    task=task,
                    power=plan.power,
                    model=model,
                    provider=provider,
                    user=user,
                    key_index=slot.index,
                    status=RequestStatus.OK,
                    usage=usage,
                    cost_usd=cost,
                    credits=credits,
                    latency_ms=latency,
                )
                record_key_success(slot, cost_usd=cost)
                return _AttemptOutcome(
                    model=model,
                    provider=provider,
                    key_index=slot.index,
                    usage=usage,
                    cost_usd=cost,
                    credits=credits,
                    request=request,
                    text=text or "",
                    vectors=vectors,
                )
        raise AllProvidersFailed(task=task, power=plan.power, errors=errors)

    def complete(
        self,
        task: str | Task,
        messages: list[dict[str, Any]],
        *,
        power: str | Power = Power.AUTO,
        user=None,
        complexity: float | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        extra: dict[str, Any] | None = None,
    ) -> ChatResult:
        task_value = normalize_task(task)
        cfg = self._config_for()
        plan = resolve_chain(
            task_value,
            power=power,
            complexity=complexity,
            config=cfg,
        )
        resolved_max_tokens = plan.max_tokens if max_tokens is None else max_tokens

        def invoke(
            adapter: ProviderAdapter,
            model: AIModel,
            api_key: str,
            timeout: float,
        ) -> tuple[str | None, list[list[float]] | None, Usage | None]:
            response = adapter.complete(
                model_id=model.model_id,
                messages=messages,
                api_key=api_key,
                timeout=timeout,
                temperature=temperature,
                max_tokens=resolved_max_tokens,
                extra=extra,
            )
            return response.text, None, response.usage

        outcome = self._call_model(
            task=task_value,
            plan=plan,
            cfg=cfg,
            user=user,
            invoke=invoke,
        )
        return ChatResult(
            text=outcome.text,
            model=outcome.model,
            usage=outcome.usage,
            cost_usd=outcome.cost_usd,
            credits=outcome.credits,
            request=outcome.request,
            provider=outcome.provider,
            key_index=outcome.key_index,
            power=plan.power,
        )

    def stream(
        self,
        task: str | Task,
        messages: list[dict[str, Any]],
        *,
        power: str | Power = Power.AUTO,
        user=None,
        complexity: float | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        extra: dict[str, Any] | None = None,
    ) -> Iterator[StreamDelta | StreamDone]:
        task_value = normalize_task(task)
        cfg = self._config_for()
        plan = resolve_chain(
            task_value,
            power=power,
            complexity=complexity,
            config=cfg,
        )
        resolved_max_tokens = plan.max_tokens if max_tokens is None else max_tokens
        errors: list[str] = []

        for model in plan.models:
            provider = getattr(model.provider, "value", model.provider)
            try:
                adapter = self._adapter_for(provider)
            except Exception as exc:
                message = f"adapter unavailable for provider {provider}: {exc}"
                errors.append(f"{model.model_id}: {message}")
                self._record(
                    task=task_value,
                    power=plan.power,
                    model=model,
                    provider=provider,
                    user=user,
                    status=RequestStatus.PROVIDER_ERROR,
                    error=message,
                )
                continue
            pool = self._pool_for(provider)
            slots = self._slots_for(adapter, pool)
            if not slots:
                message = f"no available API key for provider {provider}"
                errors.append(f"{model.model_id}: {message}")
                self._record(
                    task=task_value,
                    power=plan.power,
                    model=model,
                    provider=provider,
                    user=user,
                    status=RequestStatus.PROVIDER_ERROR,
                    error=message,
                )
                continue
            offset = pool.next_offset(len(slots))
            ordered = slots[offset:] + slots[:offset]
            for slot in ordered:
                started = time.monotonic()
                emitted: list[str] = []
                usage: Usage | None = None
                try:
                    chunks: Iterator[CompletionChunk] = adapter.stream(
                        model_id=model.model_id,
                        messages=messages,
                        api_key=slot.secret,
                        timeout=plan.timeout_seconds,
                        temperature=temperature,
                        max_tokens=resolved_max_tokens,
                        extra=extra,
                    )
                    for chunk in chunks:
                        if chunk.usage is not None:
                            usage = chunk.usage
                        if chunk.delta:
                            emitted.append(chunk.delta)
                            yield StreamDelta(chunk.delta)
                except ProviderTimeout as exc:
                    latency = self._elapsed_ms(started)
                    record_key_failure(slot, error=str(exc))
                    self._record(
                        task=task_value,
                        power=plan.power,
                        model=model,
                        provider=provider,
                        user=user,
                        key_index=slot.index,
                        status=RequestStatus.TIMEOUT,
                        error=str(exc),
                        latency_ms=latency,
                    )
                    errors.append(f"{model.model_id}[key {slot.index}]: {exc}")
                    if emitted:
                        raise AllProvidersFailed(
                            task=task_value,
                            power=plan.power,
                            errors=[*errors, "stream interrupted after partial output"],
                        ) from exc
                    break
                except ProviderError as exc:
                    latency = self._elapsed_ms(started)
                    key_error = exc.status_code in KEY_ERROR_STATUSES
                    cooldown_until = pool.cooldown_deadline(exc.retry_after) if key_error else None
                    record_key_failure(slot, error=str(exc), cooldown_until=cooldown_until)
                    self._record(
                        task=task_value,
                        power=plan.power,
                        model=model,
                        provider=provider,
                        user=user,
                        key_index=slot.index,
                        status=(
                            RequestStatus.KEY_ERROR if key_error else RequestStatus.PROVIDER_ERROR
                        ),
                        error=str(exc),
                        latency_ms=latency,
                    )
                    errors.append(f"{model.model_id}[key {slot.index}]: {exc}")
                    if emitted:
                        raise AllProvidersFailed(
                            task=task_value,
                            power=plan.power,
                            errors=[*errors, "stream interrupted after partial output"],
                        ) from exc
                    if key_error:
                        continue
                    break
                except Exception as exc:
                    latency = self._elapsed_ms(started)
                    detail = f"{type(exc).__name__}: {exc}"
                    record_key_failure(slot, error=detail)
                    self._record(
                        task=task_value,
                        power=plan.power,
                        model=model,
                        provider=provider,
                        user=user,
                        key_index=slot.index,
                        status=RequestStatus.PROVIDER_ERROR,
                        error=detail,
                        latency_ms=latency,
                    )
                    errors.append(f"{model.model_id}[key {slot.index}]: {detail}")
                    if emitted:
                        raise AllProvidersFailed(
                            task=task_value,
                            power=plan.power,
                            errors=[*errors, "stream interrupted after partial output"],
                        ) from exc
                    break

                text = "".join(emitted)
                if usage is None:
                    usage = estimate_chat_usage(messages, text)
                cost = calculate_cost_usd(model, usage)
                credits = calculate_credits(
                    cost,
                    config=cfg,
                    model=model,
                    route=plan.route,
                )
                latency = self._elapsed_ms(started)
                request = self._record(
                    task=task_value,
                    power=plan.power,
                    model=model,
                    provider=provider,
                    user=user,
                    key_index=slot.index,
                    status=RequestStatus.OK,
                    usage=usage,
                    cost_usd=cost,
                    credits=credits,
                    latency_ms=latency,
                )
                record_key_success(slot, cost_usd=cost)
                yield StreamDone(
                    text=text,
                    model=model,
                    usage=usage,
                    cost_usd=cost,
                    credits=credits,
                    request=request,
                    provider=provider,
                    key_index=slot.index,
                    power=plan.power,
                )
                return

        raise AllProvidersFailed(task=task_value, power=plan.power, errors=errors)

    def embed(self, texts: str | list[str], *, user=None) -> EmbedResult:
        if isinstance(texts, str):
            text_list = [texts]
        elif isinstance(texts, (list, tuple)):
            text_list = list(texts)
        else:
            raise ValueError("texts must be a string or a sequence of strings")
        if not text_list:
            raise ValueError("texts must not be empty")
        if any(not isinstance(text, str) or not text.strip() for text in text_list):
            raise ValueError("texts must contain non-empty strings")

        task_value = Task.EMBEDDING.value
        cfg = self._config_for()
        plan = resolve_chain(task_value, power=Power.LOW, config=cfg)

        def invoke(
            adapter: ProviderAdapter,
            model: AIModel,
            api_key: str,
            timeout: float,
        ) -> tuple[str | None, list[list[float]] | None, Usage | None]:
            response: EmbeddingResponse = adapter.embed(
                model_id=model.model_id,
                texts=text_list,
                api_key=api_key,
                timeout=timeout,
            )
            return None, response.vectors, response.usage

        outcome = self._call_model(
            task=task_value,
            plan=plan,
            cfg=cfg,
            user=user,
            invoke=invoke,
        )
        return EmbedResult(
            vectors=outcome.vectors or [],
            model=outcome.model,
            usage=outcome.usage,
            cost_usd=outcome.cost_usd,
            credits=outcome.credits,
            request=outcome.request,
            provider=outcome.provider,
            key_index=outcome.key_index,
            power=plan.power,
        )


def get_gateway(**kwargs) -> Gateway:
    return Gateway(**kwargs)
