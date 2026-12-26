import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from decimal import Decimal

import pytest
from django.core.cache import cache
from django.db import close_old_connections, connection
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from ai_engine.gateway import AllProvidersFailed
from ai_engine.models import GatewayConfig
from ai_engine.providers import Usage
from ai_engine.seeding import seed_gateway
from billing.models import (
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
    UsageRecord,
)
from billing.services import (
    adjust_credits,
    check_power_allowed,
    ensure_account,
    estimate_chat_credits,
    reconcile_reservation,
    record_chat_usage,
    release_reservation,
    reserve_credits,
    reset_due_subscriptions,
)
from conversations import generation as generation_module
from conversations.models import Conversation, Message

pytestmark = pytest.mark.django_db(transaction=True)

CHAT_URL = reverse("ai-chat")
WALLET_URL = reverse("billing-wallet")


@pytest.fixture(autouse=True)
def _sync_generation_and_cache(settings):
    settings.CHAT_GENERATION_BACKGROUND = False
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def client():
    return APIClient()


@pytest.fixture
def user_a():
    return User.objects.create_user(email="bill-a@test.com", username="billa", password="pass1234")


@pytest.fixture
def user_b():
    return User.objects.create_user(email="bill-b@test.com", username="billb", password="pass1234")


@pytest.fixture
def seeded():
    return seed_gateway(provider="mock")


def _set_wallet(user, *, free="0", paid="0"):
    wallet = user.wallet
    wallet.free_credits = Decimal(free)
    wallet.paid_credits = Decimal(paid)
    wallet.reserved_free = Decimal("0")
    wallet.reserved_paid = Decimal("0")
    wallet.save()
    return wallet


def test_signup_creates_free_wallet_subscription_and_welcome_ledger(user_a):
    wallet = user_a.wallet
    subscription = user_a.billing_subscription
    assert wallet.free_credits == Decimal("500")
    assert wallet.paid_credits == Decimal("0")
    assert wallet.reserved_free == Decimal("0")
    assert wallet.reserved_paid == Decimal("0")
    assert subscription.plan.code == "free"
    assert subscription.status == "active"
    assert subscription.current_period_end > timezone.now()

    ledger = CreditTransaction.objects.get(user=user_a, kind=LedgerKind.WELCOME)
    assert ledger.amount == Decimal("500")
    assert ledger.pool == CreditPool.FREE
    assert ledger.balance_free_after == Decimal("500")
    assert ledger.idempotency_key == f"welcome:{user_a.pk}"

    wallet2, subscription2 = ensure_account(user_a)
    assert wallet2.pk == wallet.pk
    assert subscription2.pk == subscription.pk
    assert CreditTransaction.objects.filter(user=user_a, kind=LedgerKind.WELCOME).count() == 1


def test_billing_endpoints_and_plan_switch(client, user_a):
    client.force_login(user_a)
    wallet_resp = client.get(WALLET_URL)
    assert wallet_resp.status_code == 200
    assert Decimal(wallet_resp.data["free_credits"]) == Decimal("500")
    assert Decimal(wallet_resp.data["total_available"]) == Decimal("500")
    assert wallet_resp.data["subscription"]["plan"]["code"] == "free"
    assert Decimal(wallet_resp.data["pricing"]["usd_to_bdt_rate"]) == Decimal("130")

    plans = client.get(reverse("billing-plans"))
    assert plans.status_code == 200
    assert [p["code"] for p in plans.data] == ["free", "starter", "pro"]
    assert [Decimal(p["monthly_credits"]) for p in plans.data] == [
        Decimal("500"),
        Decimal("2000"),
        Decimal("6000"),
    ]

    usage = client.get(reverse("billing-usage"))
    assert usage.status_code == 200
    assert usage.data == []

    transactions = client.get(reverse("billing-transactions"))
    assert transactions.status_code == 200
    assert [t["kind"] for t in transactions.data] == ["welcome"]

    current = client.get(reverse("billing-subscription"))
    assert current.status_code == 200
    assert current.data["plan"]["code"] == "free"

    switched = client.post(reverse("billing-subscription"), {"plan": "starter"}, format="json")
    assert switched.status_code == 200, switched.data
    assert switched.data["subscription"]["plan"]["code"] == "starter"
    assert Decimal(switched.data["free_credits"]) == Decimal("2000")
    assert CreditTransaction.objects.filter(user=user_a, kind=LedgerKind.PLAN_CHANGE).count() == 1

    bad = client.post(reverse("billing-subscription"), {"plan": "missing"}, format="json")
    assert bad.status_code == 400


def test_billing_endpoints_require_auth_and_scope_data(client, user_a, user_b):
    anonymous = APIClient()
    assert anonymous.get(WALLET_URL).status_code in (401, 403)
    assert anonymous.get(reverse("billing-plans")).status_code in (401, 403)
    assert anonymous.get(reverse("billing-usage")).status_code in (401, 403)

    client.force_login(user_b)
    data = client.get(reverse("billing-transactions")).data
    assert all(tx["kind"] == "welcome" for tx in data)
    assert CreditTransaction.objects.filter(user=user_a).count() == 1
    assert CreditTransaction.objects.filter(user=user_b).count() == 1


def test_reserve_release_and_idempotency(user_a):
    _set_wallet(user_a, free="10")
    first = reserve_credits(user_a, Decimal("6"), "chat:100")
    assert first.status == ReservationStatus.RESERVED
    wallet = user_a.wallet
    wallet.refresh_from_db()
    assert wallet.free_credits == Decimal("10.000000")
    assert wallet.paid_credits == Decimal("0")
    assert wallet.reserved_free == Decimal("6.000000")
    assert wallet.available_free == Decimal("4.000000")

    same = reserve_credits(user_a, Decimal("6"), "chat:100")
    assert same.pk == first.pk
    wallet.refresh_from_db()
    assert wallet.reserved_free == Decimal("6.000000")

    with pytest.raises(InsufficientCredits) as excinfo:
        reserve_credits(user_a, Decimal("4.000001"), "chat:101")
    assert excinfo.value.available == Decimal("4.000000")
    assert excinfo.value.required == Decimal("4.000001")

    released = release_reservation(first)
    assert released.status == ReservationStatus.RELEASED
    assert released.actual_credits == Decimal("0")
    wallet.refresh_from_db()
    assert wallet.free_credits == Decimal("10.000000")
    assert wallet.reserved_free == Decimal("0")
    assert release_reservation(first).status == ReservationStatus.RELEASED
    assert CreditTransaction.objects.filter(user=user_a, kind=LedgerKind.USAGE).count() == 0


def test_two_pool_reservation_reconcile_and_usage_ledger(user_a):
    _set_wallet(user_a, free="5", paid="10")
    reservation = reserve_credits(user_a, Decimal("8"), "chat:200")
    assert reservation.reserved_free == Decimal("5.000000")
    assert reservation.reserved_paid == Decimal("3.000000")
    wallet = user_a.wallet
    wallet.refresh_from_db()
    assert wallet.reserved_free == Decimal("5.000000")
    assert wallet.reserved_paid == Decimal("3.000000")
    assert wallet.available_free == Decimal("0")
    assert wallet.available_paid == Decimal("7.000000")

    settled = reconcile_reservation(reservation, Decimal("6"))
    assert settled.status == ReservationStatus.RECONCILED
    assert settled.actual_credits == Decimal("6.000000")
    wallet.refresh_from_db()
    assert wallet.free_credits == Decimal("0")
    assert wallet.paid_credits == Decimal("9.000000")
    assert wallet.reserved_free == Decimal("0")
    assert wallet.reserved_paid == Decimal("0")

    free_tx = CreditTransaction.objects.get(
        user=user_a, kind=LedgerKind.USAGE, pool=CreditPool.FREE
    )
    paid_tx = CreditTransaction.objects.get(
        user=user_a, kind=LedgerKind.USAGE, pool=CreditPool.PAID
    )
    assert free_tx.amount == Decimal("-5.000000")
    assert paid_tx.amount == Decimal("-1.000000")
    assert free_tx.idempotency_key == "chat:200:usage:free"
    assert paid_tx.idempotency_key == "chat:200:usage:paid"

    again = reconcile_reservation(reservation, Decimal("6"))
    assert again.pk == settled.pk
    wallet.refresh_from_db()
    assert wallet.free_credits == Decimal("0")
    assert wallet.paid_credits == Decimal("9.000000")
    assert CreditTransaction.objects.filter(user=user_a, kind=LedgerKind.USAGE).count() == 2


def test_reconcile_caps_extra_usage_and_rejects_closed_reservation(user_a):
    _set_wallet(user_a, free="5")
    reservation = reserve_credits(user_a, Decimal("2"), "chat:300")
    settled = reconcile_reservation(reservation, Decimal("100"))
    assert settled.actual_credits == Decimal("5.000000")
    wallet = user_a.wallet
    wallet.refresh_from_db()
    assert wallet.free_credits == Decimal("0")
    assert wallet.reserved_free == Decimal("0")
    assert wallet.total_available == Decimal("0")

    other = User.objects.create_user(
        email="closed@test.com", username="closed", password="pass1234"
    )
    _set_wallet(other, free="5")
    closed = release_reservation(reserve_credits(other, Decimal("1"), "chat:302"))
    with pytest.raises(ReservationClosed):
        reconcile_reservation(closed, Decimal("1"))


def test_record_chat_usage_is_idempotent(user_a):
    _set_wallet(user_a, free="10")
    reservation = reserve_credits(user_a, Decimal("3"), "chat:400")
    usage = Usage(prompt_tokens=100, completion_tokens=50, cached_tokens=10)
    kwargs = {
        "provider": "mock",
        "model_id": "mock/low",
        "usage": usage,
        "cost_usd": Decimal("0.001"),
        "credits": Decimal("2.5"),
        "message": None,
    }
    first = record_chat_usage(reservation, **kwargs)
    second = record_chat_usage(reservation, **kwargs)
    assert first.pk == second.pk
    assert UsageRecord.objects.filter(user=user_a, reference="chat:400").count() == 1
    assert first.credits == Decimal("2.500000")
    wallet = user_a.wallet
    wallet.refresh_from_db()
    assert wallet.free_credits == Decimal("7.500000")
    assert (
        CreditTransaction.objects.filter(
            user=user_a, kind=LedgerKind.USAGE, pool=CreditPool.FREE
        ).count()
        == 1
    )


def test_plan_gating_by_tier(client, user_a, user_b, seeded):
    assert check_power_allowed(user_a, "low") == "low"
    assert check_power_allowed(user_a, "medium") == "medium"
    assert check_power_allowed(user_a, "auto") == "medium"
    with pytest.raises(PlanRestriction) as excinfo:
        check_power_allowed(user_a, "high")
    assert excinfo.value.max_power == PlanPower.MEDIUM.value

    user_b.billing_subscription.plan = Plan.objects.get(code="starter")
    user_b.billing_subscription.save(update_fields=["plan", "updated_at"])
    assert check_power_allowed(user_b, "high") == "high"

    client.force_login(user_a)
    blocked = client.post(CHAT_URL, {"content": "Use high power", "power": "high"}, format="json")
    assert blocked.status_code == 403
    assert blocked.data["code"] == "plan_restriction"
    assert blocked.data["max_power"] == "medium"
    assert Conversation.objects.filter(owner=user_a).count() == 0
    assert Message.objects.filter(conversation__owner=user_a).count() == 0
    wallet = user_a.wallet
    wallet.refresh_from_db()
    assert wallet.free_credits == Decimal("500")
    assert wallet.reserved_free == Decimal("0")


def test_chat_deducts_credits_and_records_usage(client, user_a, seeded):
    client.force_login(user_a)
    response = client.post(
        CHAT_URL, {"content": "Explain the chain rule", "power": "low"}, format="json"
    )
    assert response.status_code == 201, response.data
    assistant = response.data["assistant_message"]
    credits = Decimal(assistant["credits"])
    assert credits > Decimal("0")
    wallet = user_a.wallet
    wallet.refresh_from_db()
    assert wallet.free_credits == Decimal("500") - credits
    assert wallet.paid_credits == Decimal("0")
    assert wallet.reserved_free == Decimal("0")
    assert wallet.reserved_paid == Decimal("0")

    usage = UsageRecord.objects.get(user=user_a, reference=f"chat:{assistant['id']}")
    assert usage.status == "completed"
    assert usage.message_id == assistant["id"]
    assert usage.conversation_id == response.data["conversation"]["id"]
    assert usage.provider == "mock"
    assert usage.credits == credits

    reservation = CreditReservation.objects.get(reference=f"chat:{assistant['id']}")
    assert reservation.status == ReservationStatus.RECONCILED
    usage_tx = CreditTransaction.objects.get(user=user_a, kind=LedgerKind.USAGE)
    assert usage_tx.amount == -credits
    assert usage_tx.reference == f"chat:{assistant['id']}"

    wallet_data = client.get(WALLET_URL).data
    assert Decimal(wallet_data["free_credits"]) == wallet.free_credits
    usage_data = client.get(reverse("billing-usage")).data
    assert [row["reference"] for row in usage_data] == [f"chat:{assistant['id']}"]


def test_failed_chat_generation_releases_without_deducting(client, user_a, seeded, monkeypatch):
    class FailingGateway:
        def stream(self, task, messages, **kwargs):
            raise AllProvidersFailed(task=task, power="low", errors=["primary: boom"])

    monkeypatch.setattr(generation_module, "get_gateway", lambda: FailingGateway())
    client.force_login(user_a)
    response = client.post(CHAT_URL, {"content": "This will fail", "power": "low"}, format="json")
    assert response.status_code == 201, response.data
    assistant = response.data["assistant_message"]
    assert assistant["status"] == "error"

    wallet = user_a.wallet
    wallet.refresh_from_db()
    assert wallet.free_credits == Decimal("500")
    assert wallet.reserved_free == Decimal("0")
    reservation = CreditReservation.objects.get(reference=f"chat:{assistant['id']}")
    assert reservation.status == ReservationStatus.RELEASED
    assert UsageRecord.objects.filter(user=user_a).count() == 0
    assert CreditTransaction.objects.filter(user=user_a, kind=LedgerKind.USAGE).count() == 0


def test_monthly_reset_restores_free_allowance_preserves_paid_and_is_idempotent(user_a):
    wallet = _set_wallet(user_a, free="50", paid="7")
    subscription = user_a.billing_subscription
    now = timezone.now()
    subscription.current_period_end = now - timedelta(days=2)
    subscription.save(update_fields=["current_period_end", "updated_at"])

    assert reset_due_subscriptions(now=now) == 1
    wallet.refresh_from_db()
    subscription.refresh_from_db()
    assert wallet.free_credits == Decimal("500.000000")
    assert wallet.paid_credits == Decimal("7.000000")
    assert subscription.current_period_end > now
    reset_tx = CreditTransaction.objects.get(user=user_a, kind=LedgerKind.MONTHLY_RESET)
    assert reset_tx.amount == Decimal("450.000000")
    assert reset_tx.balance_free_after == Decimal("500.000000")
    assert reset_tx.balance_paid_after == Decimal("7.000000")

    assert reset_due_subscriptions(now=now) == 0
    assert CreditTransaction.objects.filter(user=user_a, kind=LedgerKind.MONTHLY_RESET).count() == 1


def test_pricing_estimate_reflects_rate_and_service_fee_changes(settings, seeded):
    cfg = GatewayConfig.load()
    original_rate = cfg.usd_to_bdt_rate
    original_fee = cfg.service_fee_percent
    try:
        cfg.usd_to_bdt_rate = Decimal("130")
        cfg.service_fee_percent = Decimal("10")
        cfg.save(update_fields=["usd_to_bdt_rate", "service_fee_percent", "updated_at"])
        messages = [
            {"role": "system", "content": "You are a tutor."},
            {"role": "user", "content": "Explain eigenvalues and eigenvectors."},
        ]
        base = estimate_chat_credits(messages, power="low")
        cfg.usd_to_bdt_rate = Decimal("260")
        cfg.save(update_fields=["usd_to_bdt_rate", "updated_at"])
        doubled = estimate_chat_credits(messages, power="low")
        assert doubled == base * 2
        cfg.usd_to_bdt_rate = Decimal("130")
        cfg.service_fee_percent = Decimal("20")
        cfg.save(update_fields=["usd_to_bdt_rate", "service_fee_percent", "updated_at"])
        higher_fee = estimate_chat_credits(messages, power="low")
        assert higher_fee > base
    finally:
        cfg.usd_to_bdt_rate = original_rate
        cfg.service_fee_percent = original_fee
        cfg.save(update_fields=["usd_to_bdt_rate", "service_fee_percent", "updated_at"])


def test_concurrent_reservations_never_overdraw(user_a):
    _set_wallet(user_a, free="10")
    workers = 20
    barrier = threading.Barrier(workers)

    def attempt(index):
        close_old_connections()
        try:
            barrier.wait(timeout=10)
            reservation = reserve_credits(user_a, Decimal("1"), f"conc:{index}")
            return ("ok", reservation.pk)
        except InsufficientCredits:
            return ("insufficient", None)
        finally:
            connection.close()

    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(attempt, range(workers)))

    successes = [pk for kind, pk in results if kind == "ok"]
    failures = [kind for kind, _ in results if kind == "insufficient"]
    assert len(successes) == 10
    assert len(failures) == 10

    wallet = user_a.wallet
    wallet.refresh_from_db()
    assert wallet.free_credits == Decimal("10.000000")
    assert wallet.reserved_free == Decimal("10.000000")
    assert wallet.available_free == Decimal("0")
    assert (
        CreditReservation.objects.filter(user=user_a, status=ReservationStatus.RESERVED).count()
        == 10
    )


def test_adjust_credits_adds_paid_and_idempotency_key(user_a):
    wallet = adjust_credits(
        user_a,
        Decimal("25"),
        pool=CreditPool.PAID,
        kind=LedgerKind.TOP_UP,
        idempotency_key="test-topup-1",
    )
    adjust_credits(
        user_a,
        Decimal("25"),
        pool=CreditPool.PAID,
        kind=LedgerKind.TOP_UP,
        idempotency_key="test-topup-1",
    )
    wallet.refresh_from_db()
    assert wallet.free_credits == Decimal("500")
    assert wallet.paid_credits == Decimal("25")
    assert CreditTransaction.objects.filter(user=user_a, kind=LedgerKind.TOP_UP).count() == 1
