"""Document sources, immutable versions and ingestion job state."""

from __future__ import annotations

import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q

from core.models import OwnershipQuerySet


class SourceType(models.TextChoices):
    UPLOAD = "upload", "Upload"
    URL = "url", "URL"


class DocumentStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    PROCESSING = "processing", "Processing"
    NEEDS_CONFIRMATION = "needs_confirmation", "Needs confirmation"
    READY = "ready", "Ready"
    FAILED = "failed", "Failed"


class Visibility(models.TextChoices):
    PRIVATE = "private", "Private"
    COURSE = "course", "Course"
    PUBLIC = "public", "Public"


class Scope(models.TextChoices):
    PERSONAL = "personal", "Personal"
    COURSE = "course", "Course"
    CONVERSATION = "conversation", "Conversation"


class JobStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    RUNNING = "running", "Running"
    AWAITING_CONFIRMATION = "awaiting_confirmation", "Awaiting confirmation"
    COMPLETED = "completed", "Completed"
    FAILED = "failed", "Failed"


class StepStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    RUNNING = "running", "Running"
    WAITING = "waiting", "Waiting"
    COMPLETED = "completed", "Completed"
    SKIPPED = "skipped", "Skipped"
    FAILED = "failed", "Failed"


class FileKind(models.TextChoices):
    PDF = "pdf", "PDF"
    DOCX = "docx", "Word document"
    PPTX = "pptx", "Presentation"
    XLSX = "xlsx", "Spreadsheet"
    TEXT = "text", "Text"
    CSV = "csv", "CSV"
    CODE = "code", "Code"
    HTML = "html", "HTML"
    IMAGE = "image", "Image"


class DocumentQuerySet(OwnershipQuerySet):
    owner_field = "owner"

    def visible_to(self, user):
        if not getattr(user, "is_authenticated", False):
            return self.none()
        selected_courses = user.student_courses.values_list("course_id", flat=True)
        return self.filter(
            Q(owner=user)
            | Q(visibility=Visibility.PUBLIC)
            | Q(visibility=Visibility.COURSE, course__owner=user)
            | Q(
                visibility=Visibility.COURSE,
                course__is_catalogue=True,
                course_id__in=selected_courses,
            )
        ).distinct()


class Document(models.Model):
    """A source document owned by a student and optionally attached to a course/chat."""

    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="documents",
    )
    title = models.CharField(max_length=255)
    course = models.ForeignKey(
        "academic.Course",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="documents",
    )
    conversation = models.ForeignKey(
        "conversations.Conversation",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="documents",
    )
    source_type = models.CharField(max_length=16, choices=SourceType.choices)
    source_url = models.URLField(max_length=2048, blank=True, default="")
    visibility = models.CharField(
        max_length=16, choices=Visibility.choices, default=Visibility.PRIVATE
    )
    scope = models.CharField(max_length=16, choices=Scope.choices, default=Scope.PERSONAL)
    status = models.CharField(
        max_length=24, choices=DocumentStatus.choices, default=DocumentStatus.PENDING
    )
    current_version = models.ForeignKey(
        "documents.DocumentVersion",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
    )
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = DocumentQuerySet.as_manager()

    class Meta:
        ordering = ["-updated_at", "-id"]
        indexes = [
            models.Index(fields=["owner", "-updated_at"], name="doc_owner_recent"),
            models.Index(fields=["course", "status"], name="doc_course_status"),
            models.Index(fields=["conversation", "status"], name="doc_conv_status"),
        ]

    def __str__(self) -> str:
        return self.title

    def clean(self) -> None:
        super().clean()
        if self.source_type == SourceType.URL and not (self.source_url or "").strip():
            raise ValidationError({"source_url": "A URL is required for URL sources."})
        if self.scope == Scope.COURSE and not self.course_id:
            raise ValidationError({"course": "A course is required for course-scoped documents."})
        if self.scope == Scope.CONVERSATION and not self.conversation_id:
            raise ValidationError(
                {"conversation": "A conversation is required for conversation-scoped documents."}
            )
        if self.visibility == Visibility.COURSE and not self.course_id:
            raise ValidationError({"course": "Course visibility requires a course."})


class DocumentVersion(models.Model):
    """One immutable snapshot of a document's source content."""

    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="versions")
    version = models.PositiveIntegerField(default=1)
    source_type = models.CharField(max_length=16, choices=SourceType.choices)
    file_key = models.CharField(max_length=1024, blank=True, default="")
    original_filename = models.CharField(max_length=500, blank=True, default="")
    content_type = models.CharField(max_length=255, blank=True, default="")
    kind = models.CharField(max_length=24, choices=FileKind.choices, blank=True, default="")
    size_bytes = models.PositiveBigIntegerField(default=0)
    sha256 = models.CharField(max_length=64, blank=True, default="")
    page_count = models.PositiveIntegerField(null=True, blank=True)
    source_url = models.URLField(max_length=2048, blank=True, default="")
    final_url = models.URLField(max_length=2048, blank=True, default="")
    etag = models.CharField(max_length=512, blank=True, default="")
    last_modified = models.CharField(max_length=128, blank=True, default="")
    snapshot_text = models.TextField(blank=True, default="")
    fetched_at = models.DateTimeField(null=True, blank=True)
    is_current = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-version", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["document", "version"], name="doc_unique_version_number"
            )
        ]

    def __str__(self) -> str:
        return f"{self.document_id} v{self.version}"


class IngestionJob(models.Model):
    """Idempotent, resumable ingestion workflow for one document snapshot."""

    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="jobs")
    version = models.ForeignKey(
        DocumentVersion,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="jobs",
    )
    source_type = models.CharField(max_length=16, choices=SourceType.choices)
    status = models.CharField(max_length=24, choices=JobStatus.choices, default=JobStatus.PENDING)
    steps = models.JSONField(default=list, blank=True)
    progress = models.PositiveSmallIntegerField(default=0)
    attempt = models.PositiveIntegerField(default=1)
    max_attempts = models.PositiveIntegerField(default=3)
    celery_task_id = models.CharField(max_length=255, blank=True, default="")
    error = models.TextField(blank=True, default="")
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(fields=["document", "status"], name="docjob_doc_status"),
            models.Index(fields=["status", "created_at"], name="docjob_status_created"),
        ]

    def __str__(self) -> str:
        return f"IngestionJob({self.pk}, {self.document_id}, {self.status})"
