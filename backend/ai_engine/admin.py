from django.contrib import admin

from .models import (
    AIModel,
    AIRequest,
    GatewayConfig,
    ModelRoute,
    ModelRouteFallback,
    ProviderKey,
)


@admin.register(AIModel)
class AIModelAdmin(admin.ModelAdmin):
    list_display = (
        "model_id",
        "display_name",
        "provider",
        "capabilities",
        "enabled",
        "input_price_per_million",
        "output_price_per_million",
        "context_length",
    )
    list_filter = ("provider", "enabled")
    search_fields = ("model_id", "display_name")
    fieldsets = (
        (
            None,
            {
                "fields": (
                    "model_id",
                    "display_name",
                    "provider",
                    "capabilities",
                    "enabled",
                    "context_length",
                )
            },
        ),
        (
            "Prices (USD)",
            {
                "fields": (
                    "input_price_per_million",
                    "output_price_per_million",
                    "cached_input_price_per_million",
                    "embedding_price_per_million",
                    "image_price",
                    "service_fee_percent",
                )
            },
        ),
    )


class ModelRouteFallbackInline(admin.TabularInline):
    model = ModelRouteFallback
    extra = 0
    fields = ("model", "position")
    ordering = ("position", "id")


@admin.register(ModelRoute)
class ModelRouteAdmin(admin.ModelAdmin):
    list_display = (
        "task",
        "power",
        "primary",
        "fallback_list",
        "timeout_seconds",
        "max_tokens",
        "service_fee_percent",
    )
    list_filter = ("task", "power")
    search_fields = ("primary__model_id",)
    inlines = (ModelRouteFallbackInline,)

    @admin.display(description="Fallbacks")
    def fallback_list(self, obj):
        return ", ".join(entry.model.model_id for entry in obj.fallback_entries.all())


@admin.register(ModelRouteFallback)
class ModelRouteFallbackAdmin(admin.ModelAdmin):
    list_display = ("route", "model", "position")
    list_filter = ("route__task", "route__power")
    list_select_related = ("route", "route__primary", "model")


@admin.register(GatewayConfig)
class GatewayConfigAdmin(admin.ModelAdmin):
    fields = ("usd_to_bdt_rate", "service_fee_percent", "embedding_model", "updated_at")
    readonly_fields = ("updated_at",)

    def has_add_permission(self, request):
        return not GatewayConfig.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ProviderKey)
class ProviderKeyAdmin(admin.ModelAdmin):
    list_display = (
        "provider",
        "key_index",
        "key_hint",
        "is_active",
        "requests",
        "errors",
        "spend_usd",
        "in_cooldown_display",
        "last_used_at",
    )
    list_filter = ("provider", "is_active")
    readonly_fields = (
        "provider",
        "fingerprint",
        "key_hint",
        "key_index",
        "is_active",
        "requests",
        "errors",
        "spend_usd",
        "cooldown_until",
        "last_used_at",
        "last_error",
        "created_at",
        "updated_at",
    )
    fields = readonly_fields

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    @admin.display(boolean=True, description="Cooling down")
    def in_cooldown_display(self, obj):
        return obj.in_cooldown


@admin.register(AIRequest)
class AIRequestAdmin(admin.ModelAdmin):
    list_display = (
        "created_at",
        "user",
        "task",
        "power",
        "model",
        "provider",
        "key_index",
        "status",
        "prompt_tokens",
        "completion_tokens",
        "cost_usd",
        "credits",
        "latency_ms",
    )
    list_filter = ("task", "power", "status", "provider", "model")
    search_fields = ("user__email", "model__model_id", "error")
    date_hierarchy = "created_at"
    list_select_related = ("user", "model")
    readonly_fields = tuple(field.name for field in AIRequest._meta.fields)
    fields = readonly_fields

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
