"""Stepwise, resumable ingestion orchestration for uploads and URL sources."""

from __future__ import annotations

from django.db import transaction
from django.utils import timezone

from billing.services import release_reservation
from knowledge.models import (
    ExtractionMethod,
    ExtractionStatus,
    VisionStatus,
)
from knowledge.services import (
    finish_vision,
    prepare_vision_reservation,
    start_extraction,
)

from .models import (
    Document,
    DocumentStatus,
    DocumentVersion,
    IngestionJob,
    JobStatus,
    SourceType,
    StepStatus,
)
from .services import (
    DocumentPermissionError,
    DocumentStateError,
    latest_job,
    mark_job_running,
    mark_job_status,
    update_job_step,
)
from .storage import get_document_storage, version_key
from .url_fetch import fetch_url
from .validation import validate_document_bytes, validate_text_snapshot


def _step_status(job_id: int, key: str) -> str:
    job = IngestionJob.objects.filter(pk=job_id).only("steps").first()
    if job is None:
        return ""
    for step in job.steps or []:
        if step.get("key") == key:
            return step.get("status", "")
    return ""


def _fail_job(job_id: int, error: str) -> IngestionJob:
    job = IngestionJob.objects.filter(pk=job_id).only("steps").first()
    running_key = ""
    if job is not None:
        for step in job.steps or []:
            if step.get("status") == StepStatus.RUNNING.value:
                running_key = step.get("key", "")
                break
    if running_key:
        update_job_step(job_id, running_key, StepStatus.FAILED, detail=error)
    else:
        job = IngestionJob.objects.filter(pk=job_id).only("source_type").first()
        failed_key = "extract" if job and job.source_type == SourceType.UPLOAD else "fetch"
        update_job_step(job_id, failed_key, StepStatus.FAILED, detail=error)
    return mark_job_status(job_id, JobStatus.FAILED, error=error)


def _skip_step(job_id: int, key: str, detail: str) -> None:
    update_job_step(job_id, key, StepStatus.SKIPPED, detail=detail)


def _process_upload_steps(job_id: int) -> DocumentVersion:
    job = IngestionJob.objects.select_related("document", "version").get(pk=job_id)
    document = job.document
    version = job.version
    if version is None:
        raise DocumentStateError("The upload has no stored version to process.")
    storage = get_document_storage()

    if _step_status(job_id, "validate") != StepStatus.COMPLETED.value:
        update_job_step(
            job_id, "validate", StepStatus.RUNNING, detail="Checking file type, size and safety"
        )
        data = storage.read(version.file_key)
        validation = validate_document_bytes(
            data,
            version.original_filename,
            declared_content_type=version.content_type,
        )
        version.kind = validation.kind
        version.content_type = validation.content_type
        version.size_bytes = validation.size_bytes
        version.sha256 = validation.sha256
        version.page_count = validation.page_count
        version.save(update_fields=["kind", "content_type", "size_bytes", "sha256", "page_count"])
        metadata = dict(document.metadata or {})
        metadata["validation"] = validation.metadata or {}
        document.metadata = metadata
        document.save(update_fields=["metadata", "updated_at"])
        update_job_step(
            job_id,
            "validate",
            StepStatus.COMPLETED,
            detail=f"Validated {validation.kind} · {validation.size_bytes} bytes",
        )

    if _step_status(job_id, "store") != StepStatus.COMPLETED.value:
        update_job_step(job_id, "store", StepStatus.RUNNING, detail="Storing encrypted snapshot")
        if not storage.exists(version.file_key):
            raise DocumentStateError("The uploaded file is missing from document storage.")
        update_job_step(
            job_id,
            "store",
            StepStatus.COMPLETED,
            detail=f"Stored with {storage.backend_name} backend",
        )

    version.refresh_from_db()
    return version


def _remaining_steps_skipped(job_id: int, keys: list[str], detail: str) -> None:
    for key in keys:
        if _step_status(job_id, key) not in {
            StepStatus.COMPLETED.value,
            StepStatus.SKIPPED.value,
        }:
            _skip_step(job_id, key, detail)


def _finish_unchanged(job_id: int, document: Document, detail: str) -> dict:
    _remaining_steps_skipped(job_id, ["extract", "ocr", "vision"], "Source unchanged")
    update_job_step(job_id, "finalize", StepStatus.RUNNING, detail="Checking source version")
    if document.current_version_id:
        document.status = DocumentStatus.READY
        document.save(update_fields=["status", "updated_at"])
    else:
        raise DocumentStateError("URL source was unchanged but no previous version exists.")
    update_job_step(job_id, "finalize", StepStatus.COMPLETED, detail=detail)
    mark_job_status(job_id, JobStatus.COMPLETED)
    return {"job_id": job_id, "status": JobStatus.COMPLETED.value, "unchanged": True}


def _snapshot_url_result(document: Document, result, job_id: int) -> DocumentVersion:
    storage = get_document_storage()
    if result.kind == "pdf":
        validation = validate_document_bytes(
            result.data or b"",
            result.filename,
            declared_content_type="application/pdf",
        )
        payload = result.data or b""
        text = ""
    else:
        validation = validate_text_snapshot(
            result.text,
            filename=result.filename,
            source_url=document.source_url,
        )
        payload = result.text.encode("utf-8")
        text = result.text

    latest_number = (
        document.versions.order_by("-version").values_list("version", flat=True).first() or 0
    )
    version_number = latest_number + 1
    key = version_key(document, version_number, validation.original_filename)
    storage.save(key, payload)
    with transaction.atomic():
        version = DocumentVersion.objects.create(
            document=document,
            version=version_number,
            source_type=SourceType.URL,
            file_key=key,
            original_filename=validation.original_filename,
            content_type=validation.content_type,
            kind=validation.kind,
            size_bytes=validation.size_bytes,
            sha256=validation.sha256,
            page_count=validation.page_count,
            source_url=document.source_url,
            final_url=result.final_url,
            etag=result.etag,
            last_modified=result.last_modified,
            snapshot_text=text,
            fetched_at=timezone.now(),
            is_current=False,
        )
        if document.current_version_id is None:
            document.current_version = version
            document.save(update_fields=["current_version", "updated_at"])
        IngestionJob.objects.filter(pk=job_id).update(version=version)
    return version


def _process_url_steps(job_id: int) -> tuple[DocumentVersion, bool]:
    job = IngestionJob.objects.select_related("document", "version").get(pk=job_id)
    document = job.document

    if job.version_id:
        if _step_status(job_id, "snapshot") not in {
            StepStatus.COMPLETED.value,
            StepStatus.SKIPPED.value,
        }:
            update_job_step(
                job_id, "snapshot", StepStatus.COMPLETED, detail="Saved snapshot reused"
            )
        return job.version, False

    if _step_status(job_id, "fetch") == StepStatus.COMPLETED.value and not job.version_id:
        for key in ("fetch", "clean", "snapshot"):
            if _step_status(job_id, key) != StepStatus.PENDING.value:
                update_job_step(job_id, key, StepStatus.PENDING)

    current = document.current_version
    if _step_status(job_id, "fetch") != StepStatus.COMPLETED.value:
        update_job_step(job_id, "fetch", StepStatus.RUNNING, detail="Fetching source URL")
        result = fetch_url(
            document.source_url,
            etag=current.etag if current else "",
            last_modified=current.last_modified if current else "",
        )
        if result.not_modified:
            if current is None:
                raise DocumentStateError("The server returned 304 but no previous snapshot exists.")
            update_job_step(job_id, "fetch", StepStatus.COMPLETED, detail="Not modified (HTTP 304)")
            _remaining_steps_skipped(job_id, ["clean", "snapshot"], "Content not modified")
            return current, True
        if current is not None and result.sha256 == current.sha256:
            update_job_step(
                job_id, "fetch", StepStatus.COMPLETED, detail="Fetched · content unchanged"
            )
            _remaining_steps_skipped(job_id, ["clean", "snapshot"], "Content unchanged")
            return current, True

        update_job_step(
            job_id,
            "fetch",
            StepStatus.COMPLETED,
            detail=f"Fetched {result.kind.upper()} · HTTP {result.status_code}",
        )
        if result.kind == "text":
            update_job_step(
                job_id,
                "clean",
                StepStatus.RUNNING,
                detail="Removing scripts, navigation and boilerplate",
            )
            update_job_step(
                job_id, "clean", StepStatus.COMPLETED, detail="Cleaned readable text snapshot"
            )
        else:
            _skip_step(job_id, "clean", "PDF snapshot needs no HTML cleaning")

        update_job_step(job_id, "snapshot", StepStatus.RUNNING, detail="Saving immutable snapshot")
        version = _snapshot_url_result(document, result, job_id)
        metadata = dict(document.metadata or {})
        if metadata.get("auto_title") and (result.title or "").strip():
            document.title = result.title.strip()[:255]
            metadata["auto_title"] = False
            document.metadata = metadata
            document.save(update_fields=["title", "metadata", "updated_at"])
        update_job_step(
            job_id,
            "snapshot",
            StepStatus.COMPLETED,
            detail=f"Saved snapshot v{version.version} · {version.size_bytes} bytes",
        )
        return version, False

    version = job.version or document.versions.order_by("-version", "-id").first()
    if version is None:
        raise DocumentStateError("The URL snapshot is missing; retry ingestion.")
    return version, False


def _finalize_success(job_id: int, version: DocumentVersion, *, unchanged: bool = False) -> dict:
    job = IngestionJob.objects.select_related("document").get(pk=job_id)
    document = job.document
    update_job_step(job_id, "finalize", StepStatus.RUNNING, detail="Activating extracted content")
    with transaction.atomic():
        DocumentVersion.objects.filter(document=document).exclude(pk=version.pk).update(
            is_current=False
        )
        version.is_current = True
        version.save(update_fields=["is_current"])
        document.current_version = version
        document.status = DocumentStatus.READY
        document.save(update_fields=["current_version", "status", "updated_at"])
    detail = (
        f"Ready · v{version.version} unchanged"
        if unchanged
        else f"Ready · v{version.version} · {version.page_count or 0} page(s)"
    )
    update_job_step(job_id, "finalize", StepStatus.COMPLETED, detail=detail)
    result = mark_job_status(job_id, JobStatus.COMPLETED)
    return {
        "job_id": result.pk,
        "status": JobStatus.COMPLETED.value,
        "document_status": DocumentStatus.READY.value,
    }


def _process_extraction(job_id: int, document: Document, version: DocumentVersion) -> dict:
    options = {"content_hint": (document.metadata or {}).get("content_hint", "auto")}
    extract_started = False
    ocr_started = False

    def on_progress(stage: str, detail: str) -> None:
        nonlocal extract_started, ocr_started
        if stage == "ocr":
            if not extract_started:
                extract_started = True
                update_job_step(
                    job_id, "extract", StepStatus.COMPLETED, detail="Checked text layer"
                )
            if not ocr_started:
                ocr_started = True
                update_job_step(job_id, "ocr", StepStatus.RUNNING, detail=detail)
            else:
                update_job_step(job_id, "ocr", StepStatus.RUNNING, detail=detail)
            return
        if not extract_started:
            extract_started = True
            update_job_step(job_id, "extract", StepStatus.RUNNING, detail=detail)
        else:
            update_job_step(job_id, "extract", StepStatus.RUNNING, detail=detail)

    if not extract_started and _step_status(job_id, "extract") not in {
        StepStatus.RUNNING.value,
        StepStatus.COMPLETED.value,
    }:
        update_job_step(job_id, "extract", StepStatus.RUNNING, detail="Preparing extraction")

    run = start_extraction(version, options=options, progress=on_progress)

    if run.status == ExtractionStatus.FAILED:
        raise DocumentStateError(run.error or "Extraction failed.")

    update_job_step(
        job_id,
        "extract",
        StepStatus.COMPLETED,
        detail=f"Extracted {run.page_count} page(s)",
    )

    methods = set(run.pages.values_list("method", flat=True))
    ocr_count = sum(
        1 for item in methods if item in {ExtractionMethod.OCR, ExtractionMethod.HYBRID}
    )
    if ocr_count:
        update_job_step(
            job_id,
            "ocr",
            StepStatus.COMPLETED,
            detail="OCR processed scanned or image page(s)",
        )
    else:
        _skip_step(job_id, "ocr", "No scanned or image pages needed OCR")

    if run.status == ExtractionStatus.AWAITING_CONFIRMATION:
        candidates = run.vision_candidates or []
        update_job_step(
            job_id,
            "vision",
            StepStatus.WAITING,
            detail=f"{len(candidates)} page(s) flagged; confirm vision cost to continue",
        )
        mark_job_status(job_id, JobStatus.AWAITING_CONFIRMATION)
        return {
            "job_id": job_id,
            "status": JobStatus.AWAITING_CONFIRMATION.value,
            "document_status": DocumentStatus.NEEDS_CONFIRMATION.value,
            "run_id": run.pk,
        }

    if run.vision_status == VisionStatus.COMPLETED:
        update_job_step(job_id, "vision", StepStatus.COMPLETED, detail="Vision review completed")
    elif run.vision_status == VisionStatus.DECLINED:
        _skip_step(job_id, "vision", "Vision review declined; low-confidence text kept")
    else:
        _skip_step(job_id, "vision", "No low-confidence pages needed vision review")
    return _finalize_success(job_id, version)


def process_ingestion(job_id: int) -> dict:
    job = IngestionJob.objects.select_related("document", "version").filter(pk=job_id).first()
    if job is None:
        return {"job_id": job_id, "status": "missing"}
    if job.status in {JobStatus.COMPLETED, JobStatus.AWAITING_CONFIRMATION}:
        return {"job_id": job_id, "status": job.status}
    mark_job_running(job.pk)
    document = job.document
    try:
        if job.source_type == SourceType.UPLOAD:
            job.refresh_from_db()
            version = _process_upload_steps(job.pk)
            return _process_extraction(job.pk, document, version)
        version, unchanged = _process_url_steps(job.pk)
        if unchanged:
            return _finish_unchanged(job.pk, document, "Ready · source unchanged")
        return _process_extraction(job.pk, document, version)
    except Exception as exc:
        message = str(exc) or exc.__class__.__name__
        failed = _fail_job(job.pk, message)
        return {
            "job_id": failed.pk,
            "status": failed.status,
            "document_status": DocumentStatus.FAILED.value,
            "error": failed.error,
        }


def process_vision(job_id: int, run_id: int, approved: bool, reservation=None) -> dict:
    job = (
        IngestionJob.objects.select_related("document")
        .filter(pk=job_id, document__extraction_runs__id=run_id)
        .first()
    )
    if job is None:
        return {"job_id": job_id, "status": "missing"}
    run = job.document.extraction_runs.get(pk=run_id)
    if run.status == ExtractionStatus.COMPLETED:
        if job.status != JobStatus.COMPLETED:
            return _finalize_success(job.pk, run.version)
        return {"job_id": job.pk, "status": JobStatus.COMPLETED.value}

    mark_job_running(job.pk)
    detail = (
        "Transcribing flagged pages with the vision model"
        if approved
        else "Declining vision review; keeping OCR text with confidence markers"
    )
    update_job_step(job.pk, "vision", StepStatus.RUNNING, detail=detail)
    try:
        finish_vision(run, approved=approved, reservation=reservation)
        if approved:
            count = len(run.vision_candidates or [])
            update_job_step(
                job.pk,
                "vision",
                StepStatus.COMPLETED,
                detail=f"Vision review completed for {count} page(s)",
            )
        else:
            _skip_step(job.pk, "vision", "Vision review declined; low-confidence text kept")
        run.refresh_from_db()
        return _finalize_success(job.pk, run.version)
    except Exception as exc:
        message = str(exc) or exc.__class__.__name__
        update_job_step(job.pk, "vision", StepStatus.FAILED, detail=message)
        failed = mark_job_status(job.pk, JobStatus.FAILED, error=message)
        return {
            "job_id": failed.pk,
            "status": failed.status,
            "document_status": DocumentStatus.FAILED.value,
            "error": message,
        }


def confirm_vision(user, document: Document, run_id: int, approved: bool) -> dict:
    from .services import enqueue_vision

    if document.owner_id != user.id:
        raise DocumentPermissionError("Only the document owner can review vision output.")
    run = document.extraction_runs.filter(pk=run_id).first()
    if run is None:
        raise DocumentStateError("Extraction run not found for this document.")
    if (
        run.status != ExtractionStatus.AWAITING_CONFIRMATION
        or run.vision_status != VisionStatus.PENDING
    ):
        raise DocumentStateError("This extraction is not awaiting vision confirmation.")
    job = latest_job(document)
    if job is None or job.status != JobStatus.AWAITING_CONFIRMATION:
        raise DocumentStateError("No ingestion job is awaiting vision confirmation.")

    reservation = None
    if approved:
        reservation = prepare_vision_reservation(run)
    mark_job_running(job.pk)
    job.refresh_from_db()
    try:
        enqueue_vision(job, run.pk, approved)
    except Exception:
        if reservation is not None:
            release_reservation(reservation)
            run.vision_status = VisionStatus.PENDING
            run.save(update_fields=["vision_status", "updated_at"])
        mark_job_status(job.pk, JobStatus.AWAITING_CONFIRMATION)
        raise
    job.refresh_from_db()
    run.refresh_from_db()
    return {
        "job": job,
        "run": run,
        "reservation_id": reservation.pk if reservation is not None else None,
    }
