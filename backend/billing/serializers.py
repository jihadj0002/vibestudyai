from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from ai_engine.models import GatewayConfig

from .models import (
    CreditReservation,
    CreditTransaction,
    Plan,
    Subscription,
    UsageRecord,
    Wallet,
)


class PlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = Plan
        fields = (
            "id",
            "code",
            "name",
            "monthly_credits",
            "price_bdt",
            "max_power",
            "features",
            "is_default",
            "is_active",
            "sort_order",
        )


class SubscriptionSerializer(serializers.ModelSerializer):
    plan = PlanSerializer(read_only=True)

    class Meta:
        model = Subscription
        fields = (
            "id",
            "plan",
            "status",
            "current_period_start",
            "current_period_end",
            "cancel_at_period_end",
            "created_at",
            "updated_at",
        )


class WalletSerializer(serializers.ModelSerializer):
    available_free = serializers.DecimalField(max_digits=14, decimal_places=6, read_only=True)
    available_paid = serializers.DecimalField(max_digits=14, decimal_places=6, read_only=True)
    total_available = serializers.DecimalField(max_digits=14, decimal_places=6, read_only=True)
    subscription = serializers.SerializerMethodField()
    pricing = serializers.SerializerMethodField()

    class Meta:
        model = Wallet
        fields = (
            "id",
            "free_credits",
            "paid_credits",
            "reserved_free",
            "reserved_paid",
            "available_free",
            "available_paid",
            "total_available",
            "subscription",
            "pricing",
            "updated_at",
        )

    @extend_schema_field(SubscriptionSerializer)
    def get_subscription(self, obj):
        subscription = obj.user.billing_subscription
        return SubscriptionSerializer(subscription, context=self.context).data

    @extend_schema_field(OpenApiTypes.OBJECT)
    def get_pricing(self, obj):
        cfg = GatewayConfig.load()
        return {
            "usd_to_bdt_rate": str(cfg.usd_to_bdt_rate),
            "service_fee_percent": str(cfg.service_fee_percent),
            "embedding_model": cfg.embedding_model.model_id if cfg.embedding_model_id else "",
        }


class UsageRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = UsageRecord
        fields = (
            "id",
            "reference",
            "ai_request",
            "conversation",
            "message",
            "task",
            "provider",
            "model_id",
            "prompt_tokens",
            "completion_tokens",
            "cached_tokens",
            "embedding_tokens",
            "image_count",
            "tool_units",
            "cost_usd",
            "credits",
            "status",
            "created_at",
        )


class CreditTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = CreditTransaction
        fields = (
            "id",
            "kind",
            "pool",
            "amount",
            "balance_free_after",
            "balance_paid_after",
            "reference",
            "description",
            "created_at",
        )


class CreditReservationSerializer(serializers.ModelSerializer):
    class Meta:
        model = CreditReservation
        fields = (
            "id",
            "reference",
            "amount",
            "reserved_free",
            "reserved_paid",
            "actual_credits",
            "status",
            "created_at",
            "settled_at",
        )


class PlanSwitchSerializer(serializers.Serializer):
    plan = serializers.SlugField(max_length=40)
