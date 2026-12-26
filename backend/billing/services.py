"""Wallet accounting, reservations, plan checks and monthly credit resets."""

from __future__ import annotations

import time
from datetime import timedelta
from decimal import ROUND_HALF_UP, Decimal
from uuid import uuid4

from django.conf import settings
from django.db import IntegrityError, OperationalError, transaction
from django.utils import timezone

from ai_engine.costing import calculate_cost_usd, calculate_credits, quantize_money
from ai_engine.models import GatewayConfig, Power, Task
from ai_engine.providers import Usage, estimate_tokens, messages_text
from ai_engine.routing import resolve_chain, resolve_power

from .defaults import (
    DEFAULT_PLANS,
    DEFAULT_RESERVATION_MAX_TOKENS,
    FREE_PLAN_CODE,
)
from .models import (
    ZERO,
    BillingError,
    CreditPool,
    CreditReservation,
    CreditTransaction,
    InsufficientCredits,
    LedgerKind,
    Plan,
    PlanPower,
    PlanRestriction,
    ReservationClosed,
    ReservationStatus,
    Subscription,
    SubscriptionStatus,
    UsageRecord,
    UsageStatus,
    Wallet,
)

POWER_RANK = {
    PlanPower.LOW.value: 1,
    PlanPower.MEDIUM.value: 2,
    PlanPower.HIGH.value: 3,
}
PERIOD_DAYS = 30
RETRY_ATTEMPTS = 10
RETRY_DELAY_SECONDS = 0.03


def quantize_credits(value: Decimal | int | float | str) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)


def _period_end(start):
    return start + timedelta(days=PERIOD_DAYS)


def _run_with_lock_retry(operation):
    for attempt in range(RETRY_ATTEMPTS):
        try:
            return operation()
        except OperationalError as exc:
            if "locked" not in str(exc).lower() or attempt == RETRY_ATTEMPTS - 1:
                raise
            time.sleep(RETRY_DELAY_SECONDS * (attempt + 1))
    raise AssertionError("unreachable")


def ensure_plans() -> None:
    for spec in DEFAULT_PLANS:
        Plan.objects.get_or_create(code=spec["code"], defaults=spec)


def default_plan() -> Plan:
    ensure_plans()
    plan = Plan.objects.filter(is_default=True, is_active=True).order_by("sort_order", "id").first()
    if plan is not None:
        return plan
    plan = Plan.objects.filter(code=FREE_PLAN_CODE).first()
    if plan is not None:
        return plan
    return Plan.objects.filter(is_active=True).order_by("sort_order", "id").first()


def list_active_plans():
    ensure_plans()
    return Plan.objects.filter(is_active=True).order_by("sort_order", "price_bdt", "id")


def _ensure_account_once(user):
    with transaction.atomic():
        plan = default_plan()
        now = timezone.now()
        wallet, wallet_created = Wallet.objects.get_or_create(
            user=user,
            defaults={"free_credits": plan.monthly_credits, "paid_credits": ZERO},
        )
        if wallet_created:
            CreditTransaction.objects.get_or_create(
                idempotency_key=f"welcome:{user.pk}",
                defaults={
                    "user": user,
                    "wallet": wallet,
                    "kind": LedgerKind.WELCOME,
                    "pool": CreditPool.FREE,
                    "amount": plan.monthly_credits,
                    "balance_free_after": wallet.free_credits,
                    "balance_paid_after": wallet.paid_credits,
                    "reference": f"signup:{user.pk}",
                    "description": "Free plan welcome credits",
                },
            )
        subscription, _ = Subscription.objects.get_or_create(
            user=user,
            defaults={
                "plan": plan,
                "status": SubscriptionStatus.ACTIVE,
                "current_period_start": now,
                "current_period_end": _period_end(now),
            },
        )
        return wallet, subscription


def ensure_account(user):
    if user is None or not getattr(user, "is_authenticated", False):
        raise BillingError("A signed-in user is required for a wallet.")
    try:
        return _ensure_account_once(user)
    except IntegrityError:
        wallet = Wallet.objects.filter(user=user).first()
        subscription = Subscription.objects.filter(user=user).first()
        if wallet is not None and subscription is not None:
            return wallet, subscription
        return _ensure_account_once(user)


def get_wallet(user) -> Wallet:
    return ensure_account(user)[0]


def get_subscription(user) -> Subscription:
    return ensure_account(user)[1]


def plan_for_user(user) -> Plan:
    return get_subscription(user).plan


def check_power_allowed(user, power: str | Power = Power.AUTO) -> str:
    tier = resolve_power(power)
    plan = plan_for_user(user)
    if POWER_RANK[tier] > POWER_RANK.get(plan.max_power, 0):
        raise PlanRestriction(power=tier, max_power=plan.max_power, plan_code=plan.code)
    return tier


def estimate_chat_credits(messages: list[dict], *, power: str | Power = Power.AUTO) -> Decimal:
    cfg = GatewayConfig.load()
    plan = resolve_chain(Task.CHAT, power=power, config=cfg)
    prompt_tokens = estimate_tokens(messages_text(messages)) if messages else 0
    default_budget = int(
        getattr(settings, "CHAT_RESERVATION_MAX_TOKENS", DEFAULT_RESERVATION_MAX_TOKENS)
    )
    completion_budget = plan.max_tokens if plan.max_tokens is not None else default_budget
    usage = Usage(
        prompt_tokens=max(0, int(prompt_tokens)),
        completion_tokens=max(1, int(completion_budget)),
    )
    worst_case = ZERO
    for model in plan.models:
        cost = calculate_cost_usd(model, usage)
        credits = calculate_credits(cost, config=cfg, model=model, route=plan.route)
        if credits > worst_case:
            worst_case = credits
    return quantize_credits(worst_case)


def reserve_credits(user, amount: Decimal | str | int, reference: str) -> CreditReservation:
    amount = quantize_credits(amount)
    if amount < ZERO:
        raise ValueError("Reservation amount cannot be negative.")
    ensure_account(user)

    def operation():
        with transaction.atomic():
            existing = CreditReservation.objects.filter(reference=reference).first()
            if existing is not None:
                if existing.user_id != user.pk:
                    raise BillingError("Reservation reference belongs to another user.")
                return existing
            wallet = Wallet.objects.select_for_update().get(user=user)
            available_free = max(wallet.free_credits - wallet.reserved_free, ZERO)
            available_paid = max(wallet.paid_credits - wallet.reserved_paid, ZERO)
            available_total = available_free + available_paid
            if available_total < amount:
                raise InsufficientCredits(required=amount, available=available_total)
            free_hold = min(amount, available_free)
            paid_hold = amount - free_hold
            wallet.reserved_free = quantize_credits(wallet.reserved_free + free_hold)
            wallet.reserved_paid = quantize_credits(wallet.reserved_paid + paid_hold)
            wallet.save(update_fields=["reserved_free", "reserved_paid", "updated_at"])
            return CreditReservation.objects.create(
                user=user,
                wallet=wallet,
                reference=reference,
                amount=amount,
                reserved_free=free_hold,
                reserved_paid=paid_hold,
            )

    try:
        return _run_with_lock_retry(operation)
    except IntegrityError:
        existing = CreditReservation.objects.filter(reference=reference).first()
        if existing is not None and existing.user_id == user.pk:
            return existing
        raise


def release_reservation(reservation: CreditReservation | int) -> CreditReservation:
    reservation_id = getattr(reservation, "pk", reservation)

    def operation():
        with transaction.atomic():
            res = CreditReservation.objects.select_for_update().filter(pk=reservation_id).first()
            if res is None:
                raise BillingError("Reservation not found.")
            if res.status != ReservationStatus.RESERVED:
                return res
            wallet = Wallet.objects.select_for_update().get(pk=res.wallet_id)
            wallet.reserved_free = max(wallet.reserved_free - res.reserved_free, ZERO)
            wallet.reserved_paid = max(wallet.reserved_paid - res.reserved_paid, ZERO)
            wallet.save(update_fields=["reserved_free", "reserved_paid", "updated_at"])
            res.status = ReservationStatus.RELEASED
            res.actual_credits = ZERO
            res.settled_at = timezone.now()
            res.save(update_fields=["status", "actual_credits", "settled_at", "updated_at"])
            return res

    return _run_with_lock_retry(operation)


def _create_usage_ledger(
    *,
    user,
    wallet: Wallet,
    reference: str,
    pool: str,
    consumed: Decimal,
    description: str,
) -> None:
    suffix = "free" if pool == CreditPool.FREE else "paid"
    CreditTransaction.objects.get_or_create(
        idempotency_key=f"{reference}:usage:{suffix}",
        defaults={
            "user": user,
            "wallet": wallet,
            "kind": LedgerKind.USAGE,
            "pool": pool,
            "amount": -consumed,
            "balance_free_after": wallet.free_credits,
            "balance_paid_after": wallet.paid_credits,
            "reference": reference,
            "description": description,
        },
    )


def reconcile_reservation(
    reservation: CreditReservation | int,
    actual_credits: Decimal | str | int,
) -> CreditReservation:
    actual = quantize_credits(actual_credits)
    if actual < ZERO:
        raise ValueError("Actual credits cannot be negative.")
    reservation_id = getattr(reservation, "pk", reservation)

    def operation():
        with transaction.atomic():
            res = (
                CreditReservation.objects.select_for_update()
                .select_related("user")
                .filter(pk=reservation_id)
                .first()
            )
            if res is None:
                raise BillingError("Reservation not found.")
            if res.status == ReservationStatus.RECONCILED:
                return res
            if res.status == ReservationStatus.RELEASED:
                raise ReservationClosed("Cannot reconcile a released reservation.")
            wallet = Wallet.objects.select_for_update().get(pk=res.wallet_id)
            available_free = max(wallet.free_credits - wallet.reserved_free, ZERO)
            available_paid = max(wallet.paid_credits - wallet.reserved_paid, ZERO)

            consume_free = min(actual, res.reserved_free)
            remaining = actual - consume_free
            consume_paid = min(remaining, res.reserved_paid)
            remaining -= consume_paid
            if remaining > ZERO:
                extra_free = min(remaining, available_free)
                consume_free += extra_free
                remaining -= extra_free
            if remaining > ZERO:
                extra_paid = min(remaining, available_paid)
                consume_paid += extra_paid

            wallet.free_credits = quantize_credits(wallet.free_credits - consume_free)
            wallet.paid_credits = quantize_credits(wallet.paid_credits - consume_paid)
            wallet.reserved_free = max(wallet.reserved_free - res.reserved_free, ZERO)
            wallet.reserved_paid = max(wallet.reserved_paid - res.reserved_paid, ZERO)
            wallet.save(
                update_fields=[
                    "free_credits",
                    "paid_credits",
                    "reserved_free",
                    "reserved_paid",
                    "updated_at",
                ]
            )
            charged = consume_free + consume_paid
            res.actual_credits = charged
            res.status = ReservationStatus.RECONCILED
            res.settled_at = timezone.now()
            res.save(update_fields=["actual_credits", "status", "settled_at", "updated_at"])
            if consume_free > ZERO:
                _create_usage_ledger(
                    user=res.user,
                    wallet=wallet,
                    reference=res.reference,
                    pool=CreditPool.FREE,
                    consumed=consume_free,
                    description="AI usage from free allowance",
                )
            if consume_paid > ZERO:
                _create_usage_ledger(
                    user=res.user,
                    wallet=wallet,
                    reference=res.reference,
                    pool=CreditPool.PAID,
                    consumed=consume_paid,
                    description="AI usage from paid credits",
                )
            return res

    return _run_with_lock_retry(operation)


def reservation_for_message(message_id: int) -> CreditReservation | None:
    return CreditReservation.objects.filter(reference=f"chat:{message_id}").first()


def record_chat_usage(
    reservation: CreditReservation | int,
    *,
    provider: str,
    model_id: str,
    usage: Usage,
    cost_usd: Decimal,
    credits: Decimal,
    message,
    ai_request=None,
) -> UsageRecord:
    res = reconcile_reservation(reservation, credits)
    record, _ = UsageRecord.objects.get_or_create(
        reference=res.reference,
        defaults={
            "user_id": res.user_id,
            "reservation": res,
            "ai_request": ai_request,
            "conversation_id": getattr(message, "conversation_id", None),
            "message": message,
            "task": Task.CHAT.value,
            "provider": provider or "",
            "model_id": model_id or "",
            "prompt_tokens": usage.prompt_tokens,
            "completion_tokens": usage.completion_tokens,
            "cached_tokens": usage.cached_tokens,
            "embedding_tokens": getattr(usage, "embedding_tokens", 0),
            "image_count": usage.image_count,
            "cost_usd": quantize_money(cost_usd),
            "credits": res.actual_credits,
            "status": UsageStatus.COMPLETED,
        },
    )
    return record


def change_plan(user, plan_code: str) -> Subscription:
    ensure_account(user)
    plan = Plan.objects.filter(code=plan_code, is_active=True).first()
    if plan is None:
        raise BillingError("Plan not found.")
    now = timezone.now()

    def operation():
        with transaction.atomic():
            subscription = Subscription.objects.select_for_update().get(user=user)
            if subscription.plan_id == plan.pk:
                return subscription
            wallet = Wallet.objects.select_for_update().get(user=user)
            subscription.plan = plan
            subscription.status = SubscriptionStatus.ACTIVE
            subscription.current_period_start = now
            subscription.current_period_end = _period_end(now)
            subscription.cancel_at_period_end = False
            subscription.save(
                update_fields=[
                    "plan",
                    "status",
                    "current_period_start",
                    "current_period_end",
                    "cancel_at_period_end",
                    "updated_at",
                ]
            )
            target_free = max(wallet.free_credits, plan.monthly_credits)
            delta = quantize_credits(target_free - wallet.free_credits)
            if delta > ZERO:
                wallet.free_credits = quantize_credits(target_free)
                wallet.save(update_fields=["free_credits", "updated_at"])
                CreditTransaction.objects.create(
                    user=user,
                    wallet=wallet,
                    kind=LedgerKind.PLAN_CHANGE,
                    pool=CreditPool.FREE,
                    amount=delta,
                    balance_free_after=wallet.free_credits,
                    balance_paid_after=wallet.paid_credits,
                    reference=f"plan:{plan.code}",
                    idempotency_key=f"plan-change:{subscription.pk}:{uuid4().hex}",
                    description=f"Plan changed to {plan.name}",
                )
            return subscription

    return _run_with_lock_retry(operation)


def reset_subscription(subscription: Subscription, now=None) -> bool:
    now = now or timezone.now()
    subscription_id = subscription.pk

    def operation():
        with transaction.atomic():
            sub = (
                Subscription.objects.select_for_update()
                .select_related("plan", "user")
                .filter(pk=subscription_id)
                .first()
            )
            if sub is None or sub.status != SubscriptionStatus.ACTIVE:
                return False
            if sub.current_period_end > now:
                return False
            new_start = sub.current_period_end
            new_end = _period_end(new_start)
            while new_end <= now:
                new_start = new_end
                new_end = _period_end(new_start)
            wallet = Wallet.objects.select_for_update().get(user=sub.user)
            target = max(sub.plan.monthly_credits, wallet.reserved_free)
            delta = quantize_credits(target - wallet.free_credits)
            wallet.free_credits = quantize_credits(target)
            wallet.save(update_fields=["free_credits", "updated_at"])
            sub.current_period_start = new_start
            sub.current_period_end = new_end
            sub.save(update_fields=["current_period_start", "current_period_end", "updated_at"])
            CreditTransaction.objects.get_or_create(
                idempotency_key=f"reset:{sub.pk}:{new_start.isoformat()}",
                defaults={
                    "user": sub.user,
                    "wallet": wallet,
                    "kind": LedgerKind.MONTHLY_RESET,
                    "pool": CreditPool.FREE,
                    "amount": delta,
                    "balance_free_after": wallet.free_credits,
                    "balance_paid_after": wallet.paid_credits,
                    "reference": f"period:{new_start.date().isoformat()}",
                    "description": f"Monthly {sub.plan.name} credit reset",
                },
            )
            return True

    return _run_with_lock_retry(operation)


def reset_due_subscriptions(now=None) -> int:
    now = now or timezone.now()
    due = list(
        Subscription.objects.filter(
            status=SubscriptionStatus.ACTIVE,
            current_period_end__lte=now,
        ).select_related("plan", "user")
    )
    return sum(1 for subscription in due if reset_subscription(subscription, now=now))


def adjust_credits(
    user,
    amount: Decimal | str | int,
    *,
    pool: str = CreditPool.PAID,
    kind: str = LedgerKind.TOP_UP,
    reference: str | None = None,
    description: str = "",
    idempotency_key: str | None = None,
) -> Wallet:
    amount = quantize_credits(amount)
    if amount < ZERO:
        raise ValueError("Adjustment amount cannot be negative.")
    ensure_account(user)
    key = idempotency_key or f"{kind}:{user.pk}:{uuid4().hex}"

    def operation():
        with transaction.atomic():
            wallet = Wallet.objects.select_for_update().get(user=user)
            if CreditTransaction.objects.filter(idempotency_key=key).exists():
                return wallet
            field = "free_credits" if pool == CreditPool.FREE else "paid_credits"
            setattr(wallet, field, quantize_credits(getattr(wallet, field) + amount))
            wallet.save(update_fields=[field, "updated_at"])
            CreditTransaction.objects.create(
                user=user,
                wallet=wallet,
                kind=kind,
                pool=pool,
                amount=amount,
                balance_free_after=wallet.free_credits,
                balance_paid_after=wallet.paid_credits,
                reference=reference or "",
                idempotency_key=key,
                description=description,
            )
            return wallet

    return _run_with_lock_retry(operation)
