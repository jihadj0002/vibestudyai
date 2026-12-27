"""Versioned extraction runs and per-page extracted content."""

from __future__ import annotations

from django.db import models


class ExtractionStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    RUNNING = "running", "Running"
    AWAITING_CONFIRMATION = "awaiting_confirmation", "Awaiting confirmation"
    COMPLETED = "completed", "Completed"
    FAILED = "failed", "Failed"


class VisionStatus(models.TextChoices):
    NONE = "none", "Not needed"
    PENDING = "pending", "Awaiting confirmation"
    APPROVED = "approved", "Approved"
    DECLINED = "declined", "Declined"
    COMPLETED = "completed", "Completed"
    FAILED = "failed", "Failed"


class ExtractionMethod(models.TextChoices):
    NATIVE = "native", "Native text"
    OCR = "ocr", "OCR"
    VISION = "vision", "Vision model"
    HYBRID = "hybrid", "Hybrid"
    DOCUMENT = "document", "Document"
    PRESENTATION = "presentation", "Presentation"
    SPREADSHEET = "spreadsheet", "Spreadsheet"
    TEXT = "text", "Plain text"


class ExtractionRun(models.Model):
    document = models.ForeignKey(
        "documents.Document", on_delete=models.CASCADE, related_name="extraction_runs"
    )
    version = models.ForeignKey(
        "documents.DocumentVersion",
        on_delete=models.CASCADE,
        related_name="extraction_runs",
    )
    status = models.CharField(
        max_length=24, choices=ExtractionStatus.choices, default=ExtractionStatus.PENDING
    )
    processing_version = models.CharField(max_length=32, default="1.0")
    options = models.JSONField(default=dict, blank=True)
    page_count = models.PositiveIntegerField(default=0)
    average_confidence = models.FloatField(null=True, blank=True)
    low_confidence_pages = models.PositiveIntegerField(default=0)
    vision_candidates = models.JSONField(default=list, blank=True)
    vision_estimate = models.JSONField(default=dict, blank=True)
    vision_status = models.CharField(
        max_length=16, choices=VisionStatus.choices, default=VisionStatus.NONE
    )
    vision_attempt = models.PositiveIntegerField(default=0)
    error = models.TextField(blank=True, default="")
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(fields=["document", "-created_at"], name="extract_doc_recent"),
            models.Index(fields=["version", "status"], name="extract_ver_status"),
        ]

    def __str__(self) -> str:
        return f"ExtractionRun({self.pk}, doc={self.document_id}, v{self.processing_version})"


class ExtractedPage(models.Model):
    run = models.ForeignKey(ExtractionRun, on_delete=models.CASCADE, related_name="pages")
    version = models.ForeignKey(
        "documents.DocumentVersion", on_delete=models.CASCADE, related_name="pages"
    )
    page_number = models.PositiveIntegerField()
    text = models.TextField(blank=True, default="")
    layout = models.JSONField(default=list, blank=True)
    tables = models.JSONField(default=list, blank=True)
    image_key = models.CharField(max_length=1024, blank=True, default="")
    method = models.CharField(
        max_length=24, choices=ExtractionMethod.choices, default=ExtractionMethod.NATIVE
    )
    confidence = models.FloatField(default=1.0)
    low_confidence = models.BooleanField(default=False)
    vision_recommended = models.BooleanField(default=False)
    vision_reason = models.CharField(max_length=64, blank=True, default="")
    language = models.CharField(max_length=20, blank=True, default="")
    processing_version = models.CharField(max_length=32, default="1.0")
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["page_number", "id"]
        constraints = [
            models.UniqueConstraint(fields=["run", "page_number"], name="extract_unique_run_page")
        ]
        indexes = [
            models.Index(fields=["version", "page_number"], name="extract_ver_page"),
        ]

    def __str__(self) -> str:
        return f"Page {self.page_number} ({self.method}, {self.confidence:.2f})"
