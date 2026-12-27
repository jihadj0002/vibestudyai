"""Extraction orchestration, persistence and vision escalation workflow."""

from __future__ import annotations

from decimal import Decimal

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from ai_engine.models import Task
from ai_engine.providers import Usage
from billing.models import CreditReservation, UsageRecord, UsageStatus
from billing.services import reconcile_reservation, release_reservation
from documents.models import FileKind
from documents.storage import get_document_storage

from .extractors import extract_document
from .models import (
    ExtractedPage,
    ExtractionMethod,
    ExtractionRun,
    ExtractionStatus,
    VisionStatus,
)
from .vision import (
    VisionUnavailable,
    build_vision_estimate,
    reserve_vision_credits,
    transcribe_page,
)

PROCESSING_VERSION = "1.0"


class ExtractionError(Exception):
    pass


def latest_run(version) -> ExtractionRun | None:
    return ExtractionRun.objects.filter(version=version).order_by("-created_at", "-id").first()


def get_or_create_run(version, *, options: dict | None = None) -> ExtractionRun:
    existing = latest_run(version)
    if existing is not None and existing.status in {
        ExtractionStatus.PENDING,
        ExtractionStatus.RUNNING,
        ExtractionStatus.FAILED,
    }:
        if options is not None:
            existing.options = dict(options)
            existing.save(update_fields=["options", "updated_at"])
        return existing
    return ExtractionRun.objects.create(
        document=version.document,
        version=version,
        status=ExtractionStatus.PENDING,
        processing_version=PROCESSING_VERSION,
        options=dict(options or {}),
    )


def _page_image_key(version, page_number: int, extension: str) -> str:
    return (
        f"documents/{version.document.owner_id}/{version.document.uuid}/v{version.version}/"
        f"pages/page-{page_number:04d}.{extension}"
    )


def _vision_candidates(pages: list) -> list[dict]:
    candidates: list[dict] = []
    for page in pages:
        if not page.vision_recommended:
            continue
        candidates.append(
            {
                "page_number": page.page_number,
                "reasons": [item for item in (page.vision_reason or "").split(",") if item],
                "confidence": round(float(page.confidence), 4),
                "text_preview": (page.text or "")[:160],
            }
        )
    return candidates


def _save_pages(version, run: ExtractionRun, page_data: list, storage) -> list[ExtractedPage]:
    created: list[ExtractedPage] = []
    for item in page_data:
        image_key = item.image_key
        if not image_key and version.kind == FileKind.IMAGE:
            image_key = version.file_key
        page = ExtractedPage.objects.create(
            run=run,
            version=version,
            page_number=item.page_number,
            text=item.text,
            layout=item.layout,
            tables=item.tables,
            image_key=image_key,
            method=item.method,
            confidence=round(max(0.0, min(1.0, float(item.confidence))), 4),
            low_confidence=item.low_confidence,
            vision_recommended=item.vision_recommended,
            vision_reason=",".join(item.vision_reasons),
            language=item.language,
            processing_version=run.processing_version,
            metadata=item.metadata,
        )
        created.append(page)
    return created


def execute_extraction(
    run: ExtractionRun,
    version,
    *,
    progress=None,
) -> ExtractionRun:
    """Run extraction idempotently; safe to retry after a previous failure."""
    storage = get_document_storage()
    now = timezone.now()
    run.status = ExtractionStatus.RUNNING
    run.started_at = run.started_at or now
    run.finished_at = None
    run.error = ""
    run.save(update_fields=["status", "started_at", "finished_at", "error", "updated_at"])
    run.pages.all().delete()

    try:
        if not version.file_key or not storage.exists(version.file_key):
            raise ExtractionError("The source snapshot is missing from document storage.")
        data = storage.read(version.file_key)
        options = dict(run.options or {})

        def store_page_image(page_number: int, payload: bytes, extension: str) -> str:
            key = _page_image_key(version, page_number, extension)
            return storage.save(key, payload)

        def on_progress(stage: str, detail: str) -> None:
            if progress:
                progress(stage, detail)

        pages = extract_document(
            data,
            version.kind,
            options=options,
            store_image=store_page_image,
            filename=version.original_filename,
            progress=on_progress,
        )
        if not pages:
            raise ExtractionError("No pages could be extracted from the document.")
        max_pages = int(getattr(settings, "DOCUMENT_MAX_PAGES", 500))
        if len(pages) > max_pages:
            raise ExtractionError(f"Extracted page count exceeds the {max_pages}-page limit.")

        with transaction.atomic():
            saved = _save_pages(version, run, pages, storage)
            version.page_count = len(saved)
            version.save(update_fields=["page_count"])
            run.page_count = len(saved)
            run.average_confidence = round(sum(page.confidence for page in saved) / len(saved), 4)
            run.low_confidence_pages = sum(1 for page in saved if page.low_confidence)
            candidates = _vision_candidates(saved)
            run.vision_candidates = candidates
            run.vision_status = VisionStatus.NONE
            if candidates and options.get("use_vision", True):
                run.vision_estimate = build_vision_estimate(candidates)
                run.status = ExtractionStatus.AWAITING_CONFIRMATION
                run.vision_status = VisionStatus.PENDING
            else:
                run.vision_estimate = {}
                run.status = ExtractionStatus.COMPLETED
                run.finished_at = timezone.now()
            run.save()
        return run
    except Exception as exc:
        run.status = ExtractionStatus.FAILED
        run.error = str(exc)[:4000]
        run.finished_at = timezone.now()
        run.save(update_fields=["status", "error", "finished_at", "updated_at"])
        raise


def start_extraction(
    version,
    *,
    options: dict | None = None,
    progress=None,
) -> ExtractionRun:
    run = get_or_create_run(version, options=options)
    return execute_extraction(run, version, progress=progress)


def prepare_vision_reservation(run: ExtractionRun) -> CreditReservation:
    reservation, attempt, _reference = reserve_vision_credits(run)
    run.vision_attempt = attempt
    run.vision_status = VisionStatus.APPROVED
    run.save(update_fields=["vision_attempt", "vision_status", "updated_at"])
    return reservation


def _vision_reference(run: ExtractionRun) -> str:
    return f"extraction:{run.id}:vision:{run.vision_attempt}"


def _refresh_run_metrics(run: ExtractionRun) -> None:
    pages = list(run.pages.all())
    if not pages:
        return
    run.page_count = len(pages)
    run.average_confidence = round(sum(page.confidence for page in pages) / len(pages), 4)
    run.low_confidence_pages = sum(1 for page in pages if page.low_confidence)


def _record_vision_usage(
    *,
    run: ExtractionRun,
    reservation: CreditReservation,
    reference: str,
    usage: Usage,
    cost_usd: Decimal,
    credits: Decimal,
    provider: str,
    model_id: str,
    ai_request,
) -> None:
    UsageRecord.objects.update_or_create(
        reference=reference,
        defaults={
            "user": run.document.owner,
            "reservation": reservation,
            "ai_request": ai_request,
            "task": Task.VISION_OCR.value,
            "provider": provider,
            "model_id": model_id[:200],
            "prompt_tokens": usage.prompt_tokens,
            "completion_tokens": usage.completion_tokens,
            "cached_tokens": usage.cached_tokens,
            "image_count": usage.image_count,
            "cost_usd": cost_usd,
            "credits": credits,
            "status": UsageStatus.COMPLETED,
        },
    )


def finish_vision(run: ExtractionRun, *, approved: bool, reservation=None) -> ExtractionRun:
    """Apply or decline vision escalation for an extraction awaiting confirmation."""
    if approved:
        if reservation is None:
            existing = CreditReservation.objects.filter(reference=_vision_reference(run)).first()
            if existing is None:
                reservation = prepare_vision_reservation(run)
            else:
                reservation = existing
        reference = reservation.reference
        storage = get_document_storage()
        usage = Usage()
        cost_usd = Decimal("0")
        credits = Decimal("0")
        provider = ""
        model_id = ""
        ai_request = None
        try:
            candidates = list(run.vision_candidates or [])
            if not candidates:
                raise VisionUnavailable("There are no pages awaiting vision transcription.")
            for candidate in candidates:
                page = run.pages.select_related("version").get(
                    page_number=int(candidate["page_number"])
                )
                image_key = page.image_key or run.version.file_key
                if not image_key:
                    raise VisionUnavailable(
                        f"Page {page.page_number} has no image available for vision review."
                    )
                image_bytes = storage.read(image_key)
                reasons = list(candidate.get("reasons") or [])
                result, text = transcribe_page(run, page, image_bytes, reasons=reasons)
                page.text = text
                page.method = ExtractionMethod.VISION
                page.confidence = 0.95
                page.low_confidence = False
                page.vision_recommended = False
                page.vision_reason = ""
                metadata = dict(page.metadata or {})
                metadata.update(
                    {
                        "vision_reasons": reasons,
                        "vision_provider": result.provider,
                        "vision_model": result.model.model_id,
                        "vision_credits": str(result.credits),
                    }
                )
                page.metadata = metadata
                page.save()
                if result.usage is not None:
                    usage.prompt_tokens += result.usage.prompt_tokens
                    usage.completion_tokens += result.usage.completion_tokens
                    usage.cached_tokens += result.usage.cached_tokens
                    usage.image_count += result.usage.image_count
                cost_usd += result.cost_usd or Decimal("0")
                credits += result.credits or Decimal("0")
                provider = result.provider or provider
                model_id = result.model.model_id
                ai_request = result.request or ai_request

            reconciled = reconcile_reservation(reservation, credits)
            _record_vision_usage(
                run=run,
                reservation=reconciled,
                reference=reference,
                usage=usage,
                cost_usd=cost_usd,
                credits=reconciled.actual_credits,
                provider=provider,
                model_id=model_id,
                ai_request=ai_request,
            )
            _refresh_run_metrics(run)
            run.vision_status = VisionStatus.COMPLETED
            run.status = ExtractionStatus.COMPLETED
            estimate = dict(run.vision_estimate or {})
            estimate["actual_cost_usd"] = str(cost_usd)
            estimate["actual_credits"] = str(reconciled.actual_credits)
            run.vision_estimate = estimate
            run.finished_at = timezone.now()
            run.save()
            return run
        except Exception as exc:
            release_reservation(reservation)
            _refresh_run_metrics(run)
            run.vision_status = VisionStatus.FAILED
            run.status = ExtractionStatus.FAILED
            run.error = str(exc)[:4000]
            run.finished_at = timezone.now()
            run.save()
            raise

    run.vision_status = VisionStatus.DECLINED
    run.status = ExtractionStatus.COMPLETED
    run.finished_at = timezone.now()
    run.save(
        update_fields=[
            "vision_status",
            "status",
            "finished_at",
            "updated_at",
        ]
    )
    return run
