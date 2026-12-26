"""Billing: wallets, credit ledger, reservations, plans, subscriptions and usage."""

from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone

from ai_engine.models import Power, Task

ZERO = Decimal("0")
CREDIT_PLACES = Decimal("0.000001")


class PlanPower(models.TextChoices):
    LOW = Power.LOW.value, "Low"
    MEDIUM = Power.MEDIUM.value, "Medium"
    HIGH = Power.HIGH.value, "High"


class SubscriptionStatus(models.TextChoices):
    ACTIVE = "active", "Active"
    CANCELED = "canceled", "Canceled"


class CreditPool(models.TextChoices):
    FREE = "free", "Free allowance"
    PAID = "paid", "Paid credits"


class LedgerKind(models.TextChoices):
    WELCOME = "welcome", "Welcome grant"
    MONTHLY_RESET = "monthly_reset", "Monthly reset"
    PLAN_CHANGE = "plan_change", "Plan change"
    TOP_UP = "top_up", "Top-up"
    USAGE = "usage", "Usage"
    REFUND = "refund", "Refund"
    ADJUSTMENT = "adjustment", "Adjustment"


class ReservationStatus(models.TextChoices):
    RESERVED = "reserved", "Reserved"
    RECONCILED = "reconciled", "Reconciled"
    RELEASED = "released", "Released"


class UsageStatus(models.TextChoices):
    COMPLETED = "completed", "Completed"
    FAILED = "failed", "Failed"


class Plan(models.Model):
    code = models.SlugField(max_length=40, unique=True)
    name = models.CharField(max_length=80)
    monthly_credits = models.DecimalField(
        max_digits=14,
        decimal_places=6,
        default=ZERO,
        validators=[MinValueValidator(ZERO)],
    )
    price_bdt = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=ZERO,
        validators=[MinValueValidator(ZERO)],
    )
    max_power = models.CharField(max_length=10, choices=PlanPower.choices, default=PlanPower.MEDIUM)
    features = models.JSONField(default=list, blank=True)
    is_default = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["sort_order", "price_bdt", "id"]

    def __str__(self) -> str:
        return f"{self.name} ({self.code})"


class Subscription(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="billing_subscription"
    )
    plan = models.ForeignKey(Plan, on_delete=models.PROTECT, related_name="subscriptions")
    status = models.CharField(
        max_length=16, choices=SubscriptionStatus.choices, default=SubscriptionStatus.ACTIVE
    )
    current_period_start = models.DateTimeField(default=timezone.now)
    current_period_end = models.DateTimeField()
    cancel_at_period_end = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self) -> str:
        return f"{self.user} -> {self.plan.code} ({self.status})"


class Wallet(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="wallet"
    )
    free_credits = models.DecimalField(
        max_digits=14,
        decimal_places=6,
        default=ZERO,
        validators=[MinValueValidator(ZERO)],
    )
    paid_credits = models.DecimalField(
        max_digits=14,
        decimal_places=6,
        default=ZERO,
        validators=[MinValueValidator(ZERO)],
    )
    reserved_free = models.DecimalField(
        max_digits=14,
        decimal_places=6,
        default=ZERO,
        validators=[MinValueValidator(ZERO)],
    )
    reserved_paid = models.DecimalField(
        max_digits=14,
        decimal_places=6,
        default=ZERO,
        validators=[MinValueValidator(ZERO)],
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at", "-id"]

    def __str__(self) -> str:
        return f"Wallet({self.user})"

    @property
    def available_free(self) -> Decimal:
        return max(self.free_credits - self.reserved_free, ZERO)

    @property
    def available_paid(self) -> Decimal:
        return max(self.paid_credits - self.reserved_paid, ZERO)

    @property
    def total_available(self) -> Decimal:
        return self.available_free + self.available_paid


class CreditReservation(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="credit_reservations"
    )
    wallet = models.ForeignKey(Wallet, on_delete=models.CASCADE, related_name="reservations")
    reference = models.CharField(max_length=200, unique=True)
    amount = models.DecimalField(
        max_digits=14,
        decimal_places=6,
        default=ZERO,
        validators=[MinValueValidator(ZERO)],
    )
    reserved_free = models.DecimalField(
        max_digits=14,
        decimal_places=6,
        default=ZERO,
        validators=[MinValueValidator(ZERO)],
    )
    reserved_paid = models.DecimalField(
        max_digits=14,
        decimal_places=6,
        default=ZERO,
        validators=[MinValueValidator(ZERO)],
    )
    actual_credits = models.DecimalField(
        max_digits=14,
        decimal_places=6,
        default=ZERO,
        validators=[MinValueValidator(ZERO)],
    )
    status = models.CharField(
        max_length=16,
        choices=ReservationStatus.choices,
        default=ReservationStatus.RESERVED,
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    settled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(fields=["user", "status"], name="billing_res_user_status"),
        ]

    def __str__(self) -> str:
        return f"{self.reference} ({self.status})"


class CreditTransaction(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="credit_transactions"
    )
    wallet = models.ForeignKey(Wallet, on_delete=models.CASCADE, related_name="transactions")
    kind = models.CharField(max_length=20, choices=LedgerKind.choices)
    pool = models.CharField(max_length=10, choices=CreditPool.choices)
    amount = models.DecimalField(
        max_digits=14,
        decimal_places=6,
        help_text="Signed change: positive credits added, negative credits spent.",
    )
    balance_free_after = models.DecimalField(max_digits=14, decimal_places=6, default=ZERO)
    balance_paid_after = models.DecimalField(max_digits=14, decimal_places=6, default=ZERO)
    reference = models.CharField(max_length=200, blank=True, default="")
    idempotency_key = models.CharField(max_length=200, unique=True)
    description = models.CharField(max_length=255, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(fields=["user", "-created_at"], name="billing_tx_user_recent"),
        ]

    def __str__(self) -> str:
        return f"{self.kind} {self.amount} {self.pool} for {self.user_id}"


class UsageRecord(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="usage_records"
    )
    reservation = models.OneToOneField(
        CreditReservation,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="usage_record",
    )
    reference = models.CharField(max_length=200, unique=True)
    ai_request = models.ForeignKey(
        "ai_engine.AIRequest",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="usage_records",
    )
    conversation = models.ForeignKey(
        "conversations.Conversation",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="usage_records",
    )
    message = models.ForeignKey(
        "conversations.Message",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="usage_records",
    )
    task = models.CharField(max_length=40, choices=Task.choices, default=Task.CHAT)
    provider = models.CharField(max_length=30, blank=True, default="")
    model_id = models.CharField(max_length=200, blank=True, default="")
    prompt_tokens = models.PositiveIntegerField(default=0)
    completion_tokens = models.PositiveIntegerField(default=0)
    cached_tokens = models.PositiveIntegerField(default=0)
    embedding_tokens = models.PositiveIntegerField(default=0)
    image_count = models.PositiveIntegerField(default=0)
    tool_units = models.PositiveIntegerField(default=0)
    cost_usd = models.DecimalField(max_digits=12, decimal_places=6, default=ZERO)
    credits = models.DecimalField(max_digits=14, decimal_places=6, default=ZERO)
    status = models.CharField(
        max_length=16, choices=UsageStatus.choices, default=UsageStatus.COMPLETED
    )
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(fields=["user", "-created_at"], name="billing_usage_user_recent"),
        ]

    def __str__(self) -> str:
        return f"{self.reference} {self.credits} credits"


class BillingError(Exception):
    pass


class InsufficientCredits(BillingError):
    def __init__(self, required: Decimal, available: Decimal) -> None:
        self.required = required
        self.available = available
        super().__init__(f"Insufficient credits: need {required}, available {available}.")


class PlanRestriction(BillingError):
    def __init__(self, power: str, max_power: str, plan_code: str) -> None:
        self.power = power
        self.max_power = max_power
        self.plan_code = plan_code
        super().__init__(
            f"AI power '{power}' is not available on the {plan_code} plan (maximum: {max_power})."
        )


class ReservationClosed(BillingError):
    pass
