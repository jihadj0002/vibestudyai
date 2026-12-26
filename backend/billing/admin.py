from django.contrib import admin

from .models import (
    CreditReservation,
    CreditTransaction,
    Plan,
    Subscription,
    UsageRecord,
    Wallet,
)


@admin.register(Plan)
class PlanAdmin(admin.ModelAdmin):
    list_display = (
        "code",
        "name",
        "monthly_credits",
        "price_bdt",
        "max_power",
        "is_default",
        "is_active",
        "sort_order",
    )
    list_filter = ("is_active", "is_default", "max_power")
    search_fields = ("code", "name")


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "plan",
        "status",
        "current_period_start",
        "current_period_end",
        "cancel_at_period_end",
    )
    list_filter = ("status", "plan")
    search_fields = ("user__email",)
    autocomplete_fields = ("user",)


@admin.register(Wallet)
class WalletAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "free_credits",
        "paid_credits",
        "reserved_free",
        "reserved_paid",
        "updated_at",
    )
    search_fields = ("user__email",)
    autocomplete_fields = ("user",)


@admin.register(CreditReservation)
class CreditReservationAdmin(admin.ModelAdmin):
    list_display = (
        "reference",
        "user",
        "amount",
        "actual_credits",
        "status",
        "created_at",
        "settled_at",
    )
    list_filter = ("status",)
    search_fields = ("reference", "user__email")
    readonly_fields = ("reference", "user", "wallet", "created_at", "updated_at", "settled_at")


@admin.register(CreditTransaction)
class CreditTransactionAdmin(admin.ModelAdmin):
    list_display = (
        "created_at",
        "user",
        "kind",
        "pool",
        "amount",
        "balance_free_after",
        "balance_paid_after",
        "description",
    )
    list_filter = ("kind", "pool")
    search_fields = ("user__email", "reference", "description")
    readonly_fields = (
        "user",
        "wallet",
        "kind",
        "pool",
        "amount",
        "balance_free_after",
        "balance_paid_after",
        "reference",
        "idempotency_key",
        "description",
        "created_at",
    )


@admin.register(UsageRecord)
class UsageRecordAdmin(admin.ModelAdmin):
    list_display = (
        "created_at",
        "user",
        "task",
        "provider",
        "model_id",
        "prompt_tokens",
        "completion_tokens",
        "credits",
        "status",
    )
    list_filter = ("task", "status", "provider")
    search_fields = ("user__email", "model_id", "reference")
    readonly_fields = (
        "user",
        "reservation",
        "reference",
        "ai_request",
        "conversation",
        "message",
        "created_at",
    )
