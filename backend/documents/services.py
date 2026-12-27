"""Document creation, job scaffolding, retry/refetch helpers and storage cleanup."""

from __future__ import annotations

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from academic.models import Course
from conversations.models import Conversation

from .models import (
    Document,
    DocumentStatus,
    DocumentVersion,
    IngestionJob,
    JobStatus,
    Scope,
    SourceType,
    StepStatus,
    Visibility,
)
from .storage import get_document_storage, version_key
from .url_fetch import URLFetchError, validate_url
from .validation import (
    DocumentValidationError,
    validate_document_bytes,
)


class DocumentPermissionError(Exception):
    pass


class DocumentStateError(Exception):
    pass


STEP_LABELS = {
    "validate": "Validate file",
    "store": "Store securely",
    "fetch": "Fetch URL",
    "clean": "Clean content",
    "snapshot": "Save snapshot",
    "extract": "Extract content",
    "ocr": "OCR pages",
    "vision": "Vision review",
    "finalize": "Finalize",
}

STEP_KEYS = {
    SourceType.UPLOAD: ["validate", "store", "extract", "ocr", "vision", "finalize"],
    SourceType.URL: ["fetch", "clean", "snapshot", "extract", "ocr", "vision", "finalize"],
}


def _now_iso():
    return timezone.now().isoformat()


def initial_steps(source_type: str) -> list[dict]:
    return [
        {
            "key": key,
            "label": STEP_LABELS[key],
            "status": StepStatus.PENDING.value,
            "detail": "",
            "started_at": None,
            "finished_at": None,
        }
        for key in STEP_KEYS[source_type]
    ]


def _compute_progress(steps: list[dict]) -> int:
    if not steps:
        return 0
    done = sum(
        1
        for step in steps
        if step.get("status") in {StepStatus.COMPLETED.value, StepStatus.SKIPPED.value}
    )
    return min(100, round(done * 100 / len(steps)))


def _update_job(job_id: int, mutator) -> IngestionJob:
    with transaction.atomic():
        job = (
            IngestionJob.objects.select_for_update()
            .select_related("document", "version")
            .get(pk=job_id)
        )
        mutator(job)
        job.progress = _compute_progress(job.steps or [])
        job.save()
        return job


def update_job_step(
    job_id: int,
    key: str,
    status: str,
    *,
    detail: str | None = None,
    count_started: bool = True,
) -> IngestionJob:
    def mutate(job):
        steps = list(job.steps or [])
        now = _now_iso()
        for step in steps:
            if step.get("key") != key:
                continue
            step["status"] = status
            if detail is not None:
                step["detail"] = detail[:500]
            if status == StepStatus.RUNNING.value and count_started and not step.get("started_at"):
                step["started_at"] = now
            if status in {
                StepStatus.COMPLETED.value,
                StepStatus.SKIPPED.value,
                StepStatus.FAILED.value,
            }:
                step["finished_at"] = now
            if status in {StepStatus.PENDING.value, StepStatus.WAITING.value}:
                step["finished_at"] = None
            break
        job.steps = steps

    return _update_job(job_id, mutate)


def mark_job_running(job_id: int) -> IngestionJob:
    def mutate(job):
        job.status = JobStatus.RUNNING
        job.error = ""
        job.started_at = job.started_at or timezone.now()
        job.finished_at = None
        job.document.status = DocumentStatus.PROCESSING
        job.document.save(update_fields=["status", "updated_at"])

    return _update_job(job_id, mutate)


def mark_job_status(job_id: int, status: str, *, error: str = "") -> IngestionJob:
    def mutate(job):
        job.status = status
        if error:
            job.error = error[:4000]
        if status in {JobStatus.COMPLETED.value, JobStatus.FAILED.value}:
            job.finished_at = timezone.now()
        if status == JobStatus.COMPLETED.value:
            job.progress = 100
        if status == JobStatus.FAILED.value:
            job.document.status = DocumentStatus.FAILED
            job.document.save(update_fields=["status", "updated_at"])
        if status == JobStatus.AWAITING_CONFIRMATION.value:
            job.document.status = DocumentStatus.NEEDS_CONFIRMATION
            job.document.save(update_fields=["status", "updated_at"])

    return _update_job(job_id, mutate)


def _resolve_scope(
    user,
    *,
    course_id=None,
    conversation_id=None,
    scope: str | None = None,
    visibility: str | None = None,
):
    course = None
    conversation = None
    if course_id not in (None, ""):
        course = Course.objects.filter(pk=course_id).first()
        if course is None:
            raise DocumentPermissionError("Course not found.")
        if course.owner_id != user.id:
            raise DocumentPermissionError(
                "Only the course owner can attach materials to this course."
            )
    if conversation_id not in (None, ""):
        conversation = Conversation.objects.filter(pk=conversation_id, owner=user).first()
        if conversation is None:
            raise DocumentPermissionError("Conversation not found.")
    normalized_scope = str(scope or "").strip().lower()
    if not normalized_scope:
        if conversation is not None:
            normalized_scope = Scope.CONVERSATION
        elif course is not None:
            normalized_scope = Scope.COURSE
        else:
            normalized_scope = Scope.PERSONAL
    if normalized_scope not in Scope.values:
        raise ValidationError({"scope": "Invalid scope."})
    if normalized_scope == Scope.COURSE and course is None:
        raise ValidationError({"course": "A course is required for course scope."})
    if normalized_scope == Scope.CONVERSATION and conversation is None:
        raise ValidationError(
            {"conversation": "A conversation is required for conversation scope."}
        )
    normalized_visibility = str(visibility or "").strip().lower()
    if not normalized_visibility:
        normalized_visibility = (
            Visibility.COURSE if normalized_scope == Scope.COURSE else Visibility.PRIVATE
        )
    if normalized_visibility not in Visibility.values:
        raise ValidationError({"visibility": "Invalid visibility."})
    if normalized_visibility == Visibility.COURSE and course is None:
        raise ValidationError({"course": "Course visibility requires a course."})
    if normalized_scope == Scope.CONVERSATION and normalized_visibility != Visibility.PRIVATE:
        raise ValidationError({"visibility": "Conversation-scoped documents must remain private."})
    return course, conversation, normalized_scope, normalized_visibility


def _clean_title(title: str, fallback: str) -> str:
    value = " ".join(str(title or "").split()).strip()
    return (value or fallback)[:255]


def _next_version_number(document: Document) -> int:
    latest = document.versions.order_by("-version").values_list("version", flat=True).first()
    return (latest or 0) + 1


def _create_job(document: Document, version: DocumentVersion | None) -> IngestionJob:
    return IngestionJob.objects.create(
        document=document,
        version=version,
        source_type=document.source_type,
        status=JobStatus.PENDING,
        steps=initial_steps(document.source_type),
        max_attempts=int(getattr(settings, "INGESTION_MAX_ATTEMPTS", 3)),
    )


def create_upload_document(
    user,
    *,
    file_bytes: bytes,
    filename: str,
    content_type: str = "",
    title: str = "",
    course_id=None,
    conversation_id=None,
    visibility: str | None = None,
    scope: str | None = None,
    content_hint: str = "auto",
) -> tuple[Document, IngestionJob]:
    validation = validate_document_bytes(
        file_bytes, filename, declared_content_type=content_type or ""
    )
    course, conversation, resolved_scope, resolved_visibility = _resolve_scope(
        user,
        course_id=course_id,
        conversation_id=conversation_id,
        scope=scope,
        visibility=visibility,
    )
    fallback_title = validation.original_filename.rsplit(".", 1)[0] or "Untitled document"
    storage = get_document_storage()
    with transaction.atomic():
        document = Document.objects.create(
            owner=user,
            title=_clean_title(title, fallback_title),
            course=course,
            conversation=conversation,
            source_type=SourceType.UPLOAD,
            visibility=resolved_visibility,
            scope=resolved_scope,
            status=DocumentStatus.PENDING,
            metadata={
                "content_hint": content_hint
                if content_hint in {"auto", "handwriting", "equation"}
                else "auto",
                "validation": validation.metadata or {},
            },
        )
        version_number = 1
        key = version_key(document, version_number, validation.original_filename)
        version = DocumentVersion.objects.create(
            document=document,
            version=version_number,
            source_type=SourceType.UPLOAD,
            file_key=key,
            original_filename=validation.original_filename,
            content_type=validation.content_type,
            kind=validation.kind,
            size_bytes=validation.size_bytes,
            sha256=validation.sha256,
            page_count=validation.page_count,
            is_current=True,
        )
        storage.save(key, file_bytes)
        document.current_version = version
        document.save(update_fields=["current_version", "updated_at"])
        job = _create_job(document, version)
    return document, job


def create_url_document(
    user,
    *,
    url: str,
    title: str = "",
    course_id=None,
    conversation_id=None,
    visibility: str | None = None,
    scope: str | None = None,
    content_hint: str = "auto",
) -> tuple[Document, IngestionJob]:
    try:
        validate_url(url)
    except URLFetchError as exc:
        raise DocumentValidationError(exc.message, code=exc.code) from exc
    course, conversation, resolved_scope, resolved_visibility = _resolve_scope(
        user,
        course_id=course_id,
        conversation_id=conversation_id,
        scope=scope,
        visibility=visibility,
    )
    auto_title = not str(title or "").strip()
    fallback = urlparse_host(url) or "URL source"
    with transaction.atomic():
        document = Document.objects.create(
            owner=user,
            title=_clean_title(title, fallback),
            course=course,
            conversation=conversation,
            source_type=SourceType.URL,
            source_url=url.strip(),
            visibility=resolved_visibility,
            scope=resolved_scope,
            status=DocumentStatus.PENDING,
            metadata={
                "content_hint": content_hint
                if content_hint in {"auto", "handwriting", "equation"}
                else "auto",
                "auto_title": auto_title,
            },
        )
        job = _create_job(document, None)
    return document, job


def urlparse_host(url: str) -> str:
    from urllib.parse import urlsplit

    try:
        return urlsplit(url).hostname or ""
    except ValueError:
        return ""


def enqueue_ingestion(job: IngestionJob) -> IngestionJob:
    from .tasks import run_ingestion_job

    result = run_ingestion_job.delay(job.pk)
    if getattr(result, "id", None):
        IngestionJob.objects.filter(pk=job.pk).update(celery_task_id=str(result.id))
        job.celery_task_id = str(result.id)
    return job


def enqueue_vision(job: IngestionJob, run_id: int, approved: bool):
    from .tasks import resume_vision

    result = resume_vision.delay(job.pk, run_id, approved)
    if getattr(result, "id", None):
        IngestionJob.objects.filter(pk=job.pk).update(celery_task_id=str(result.id))
    return result


def retry_job(user, document: Document) -> IngestionJob:
    if document.owner_id != user.id:
        raise DocumentPermissionError("Only the document owner can retry ingestion.")
    job = document.jobs.order_by("-created_at", "-id").first()
    if job is None:
        raise DocumentStateError("This document has no ingestion job to retry.")
    if job.status != JobStatus.FAILED:
        raise DocumentStateError("Only failed ingestion jobs can be retried.")
    if job.attempt >= job.max_attempts:
        raise DocumentStateError("Maximum ingestion attempts reached.")
    with transaction.atomic():
        job.attempt += 1
        job.status = JobStatus.PENDING
        job.error = ""
        job.finished_at = None
        steps = list(job.steps or [])
        reset = False
        for step in steps:
            if step.get("status") == StepStatus.FAILED.value:
                reset = True
                step["status"] = StepStatus.PENDING.value
                step["detail"] = ""
                step["started_at"] = None
                step["finished_at"] = None
            elif reset and step.get("status") in {
                StepStatus.RUNNING.value,
                StepStatus.WAITING.value,
            }:
                step["status"] = StepStatus.PENDING.value
                step["started_at"] = None
                step["finished_at"] = None
        job.steps = steps
        job.progress = _compute_progress(steps)
        job.save()
        document.status = DocumentStatus.PROCESSING
        document.save(update_fields=["status", "updated_at"])
    return job


def create_refetch_job(user, document: Document) -> IngestionJob:
    if document.owner_id != user.id:
        raise DocumentPermissionError("Only the document owner can re-fetch this URL.")
    if document.source_type != SourceType.URL:
        raise DocumentStateError("Only URL sources can be re-fetched.")
    active = document.jobs.filter(
        status__in=[JobStatus.PENDING, JobStatus.RUNNING, JobStatus.AWAITING_CONFIRMATION]
    ).exists()
    if active:
        raise DocumentStateError("An ingestion job is already running for this document.")
    try:
        validate_url(document.source_url)
    except URLFetchError as exc:
        raise DocumentValidationError(exc.message, code=exc.code) from exc
    with transaction.atomic():
        job = _create_job(document, None)
        document.status = DocumentStatus.PROCESSING
        document.save(update_fields=["status", "updated_at"])
    return job


def delete_document(document: Document) -> None:
    storage = get_document_storage()
    keys: set[str] = set()
    for version in document.versions.all():
        if version.file_key:
            keys.add(version.file_key)
        for page in version.pages.all():
            if page.image_key:
                keys.add(page.image_key)
    for key in keys:
        try:
            storage.delete(key)
        except Exception:
            pass
    document.delete()


def latest_job(document: Document):
    return document.jobs.order_by("-created_at", "-id").first()


def latest_extraction(document: Document):
    from knowledge.models import ExtractionRun

    return ExtractionRun.objects.filter(document=document).order_by("-created_at", "-id").first()
