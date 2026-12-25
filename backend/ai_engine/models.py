"""AI gateway data model: models, routes, key-pool accounting and call logs."""

from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


class Provider(models.TextChoices):
    MOCK = "mock", "Mock"
    OPENROUTER = "openrouter", "OpenRouter"
    OLLAMA = "ollama", "Ollama"


class Capability(models.TextChoices):
    TEXT = "text", "Text"
    VISION = "vision", "Vision"
    EMBEDDING = "embedding", "Embedding"
    TOOLS = "tools", "Tools"
    LONG_CONTEXT = "long_context", "Long context"


class Task(models.TextChoices):
    CHAT = "chat", "Chat"
    CLASSIFY = "classify", "Classify"
    MATH = "math", "Math"
    CODING = "coding", "Coding"
    ASSIGNMENT = "assignment", "Assignment"
    REPORT = "report", "Report"
    EXAM = "exam", "Exam"
    VISION_OCR = "vision_ocr", "Vision OCR"
    IMAGE_QUESTION = "image_question", "Image question"
    EXTRACTION = "extraction", "Extraction"
    DOC_SUMMARY = "doc_summary", "Document summary"
    MEMORY = "memory", "Memory"
    CONVERSATION_SUMMARY = "conversation_summary", "Conversation summary"
    RERANK = "rerank", "Rerank"
    EMBEDDING = "embedding", "Embedding"


class Power(models.TextChoices):
    AUTO = "auto", "Auto"
    LOW = "low", "Low"
    MEDIUM = "medium", "Medium"
    HIGH = "high", "High"


ROUTE_POWER_CHOICES = [
    (Power.LOW.value, "Low"),
    (Power.MEDIUM.value, "Medium"),
    (Power.HIGH.value, "High"),
]


class RequestStatus(models.TextChoices):
    OK = "ok", "OK"
    KEY_ERROR = "key_error", "Key error"
    PROVIDER_ERROR = "provider_error", "Provider error"
    TIMEOUT = "timeout", "Timeout"


def validate_capabilities(value) -> None:
    if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
        raise ValidationError("Capabilities must be a list of capability keys.")
    unknown = sorted(set(value) - set(Capability.values))
    if unknown:
        raise ValidationError(f"Unknown capabilities: {', '.join(unknown)}.")


class AIModel(models.Model):
    """Admin-editable model catalogue. Prices are in USD."""

    model_id = models.CharField(max_length=200, unique=True)
    display_name = models.CharField(max_length=200, blank=True, default="")
    provider = models.CharField(
        max_length=30, choices=Provider.choices, default=Provider.OPENROUTER
    )
    capabilities = models.JSONField(default=list, blank=True, validators=[validate_capabilities])
    input_price_per_million = models.DecimalField(
        max_digits=12,
        decimal_places=6,
        default=Decimal("0"),
        validators=[MinValueValidator(Decimal("0"))],
    )
    output_price_per_million = models.DecimalField(
        max_digits=12,
        decimal_places=6,
        default=Decimal("0"),
        validators=[MinValueValidator(Decimal("0"))],
    )
    cached_input_price_per_million = models.DecimalField(
        max_digits=12,
        decimal_places=6,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("0"))],
    )
    embedding_price_per_million = models.DecimalField(
        max_digits=12,
        decimal_places=6,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("0"))],
    )
    image_price = models.DecimalField(
        max_digits=12,
        decimal_places=6,
        default=Decimal("0"),
        validators=[MinValueValidator(Decimal("0"))],
    )
    context_length = models.PositiveIntegerField(default=0)
    service_fee_percent = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("0"))],
    )
    enabled = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["provider", "model_id"]

    def __str__(self) -> str:
        return self.model_id

    def supports(self, capability: str) -> bool:
        return capability in (self.capabilities or [])


class ModelRoute(models.Model):
    task = models.CharField(max_length=40, choices=Task.choices)
    power = models.CharField(max_length=10, choices=ROUTE_POWER_CHOICES)
    primary = models.ForeignKey(AIModel, on_delete=models.PROTECT, related_name="primary_routes")
    fallbacks = models.ManyToManyField(
        AIModel,
        through="ModelRouteFallback",
        blank=True,
        related_name="fallback_routes",
    )
    timeout_seconds = models.PositiveSmallIntegerField(default=60)
    max_tokens = models.PositiveIntegerField(null=True, blank=True)
    service_fee_percent = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("0"))],
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["task", "power"]
        constraints = [
            models.UniqueConstraint(fields=["task", "power"], name="ai_engine_unique_task_power"),
        ]

    def __str__(self) -> str:
        return f"{self.task}/{self.power} -> {self.primary}"


class ModelRouteFallback(models.Model):
    route = models.ForeignKey(
        ModelRoute,
        on_delete=models.CASCADE,
        related_name="fallback_entries",
    )
    model = models.ForeignKey(AIModel, on_delete=models.CASCADE, related_name="fallback_entries")
    position = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["position", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["route", "model"], name="ai_engine_unique_route_fallback"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.route} fallback #{self.position}: {self.model}"


class ProviderKey(models.Model):
    """Accounting for one API key slot. The raw secret is never stored here."""

    provider = models.CharField(max_length=30, choices=Provider.choices)
    fingerprint = models.CharField(max_length=64)
    key_hint = models.CharField(max_length=32, blank=True, default="")
    key_index = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    requests = models.PositiveIntegerField(default=0)
    errors = models.PositiveIntegerField(default=0)
    spend_usd = models.DecimalField(max_digits=14, decimal_places=6, default=Decimal("0"))
    cooldown_until = models.DateTimeField(null=True, blank=True)
    last_used_at = models.DateTimeField(null=True, blank=True)
    last_error = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["provider", "key_index"]
        constraints = [
            models.UniqueConstraint(
                fields=["provider", "fingerprint"], name="ai_engine_unique_provider_key"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.provider} key #{self.key_index} {self.key_hint}".strip()

    @property
    def in_cooldown(self) -> bool:
        return bool(self.cooldown_until and self.cooldown_until > timezone.now())


class GatewayConfig(models.Model):
    """Singleton admin-editable gateway settings."""

    usd_to_bdt_rate = models.DecimalField(
        max_digits=10,
        decimal_places=4,
        default=Decimal("130"),
        validators=[MinValueValidator(Decimal("0"))],
    )
    service_fee_percent = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        default=Decimal("10"),
        validators=[MinValueValidator(Decimal("0"))],
    )
    embedding_model = models.ForeignKey(
        AIModel,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="embedding_configs",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "AI gateway config"
        verbose_name_plural = "AI gateway config"

    def __str__(self) -> str:
        return "AI gateway config"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls) -> "GatewayConfig":
        rate = Decimal(str(getattr(settings, "USAGE_USD_TO_BDT", "130")))
        fee = Decimal(str(getattr(settings, "SERVICE_FEE_PERCENT", "10")))
        obj, _ = cls.objects.get_or_create(
            pk=1,
            defaults={"usd_to_bdt_rate": rate, "service_fee_percent": fee},
        )
        return obj


class AIRequest(models.Model):
    """One provider attempt performed by the gateway."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ai_requests",
    )
    task = models.CharField(max_length=40, choices=Task.choices)
    power = models.CharField(max_length=10, choices=ROUTE_POWER_CHOICES)
    provider = models.CharField(max_length=30, choices=Provider.choices)
    model = models.ForeignKey(AIModel, on_delete=models.PROTECT, related_name="requests")
    key_index = models.PositiveIntegerField(null=True, blank=True)
    prompt_tokens = models.PositiveIntegerField(default=0)
    completion_tokens = models.PositiveIntegerField(default=0)
    cached_tokens = models.PositiveIntegerField(default=0)
    image_count = models.PositiveIntegerField(default=0)
    cost_usd = models.DecimalField(max_digits=14, decimal_places=6, default=Decimal("0"))
    credits = models.DecimalField(max_digits=14, decimal_places=6, default=Decimal("0"))
    latency_ms = models.PositiveIntegerField(default=0)
    status = models.CharField(
        max_length=20, choices=RequestStatus.choices, default=RequestStatus.OK
    )
    error = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(fields=["user", "created_at"], name="ai_engine_req_user_idx"),
            models.Index(fields=["task", "created_at"], name="ai_engine_req_task_idx"),
            models.Index(fields=["status", "created_at"], name="ai_engine_req_status_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.task} {self.model.model_id} [{self.status}]"

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens
