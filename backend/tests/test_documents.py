from __future__ import annotations

import io
import zipfile
from decimal import Decimal

import pymupdf
import pytest
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from PIL import Image, ImageDraw
from rest_framework.test import APIClient

from accounts.models import User
from ai_engine.seeding import seed_gateway
from billing.models import UsageRecord
from billing.services import ensure_account
from documents import ingestion
from documents.models import (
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
from documents.storage import get_document_storage
from documents.tasks import resume_vision, run_ingestion_job
from documents.url_fetch import URLFetchError, URLFetchResult, validate_url
from knowledge.models import (
    ExtractionMethod,
    ExtractionRun,
    ExtractionStatus,
    VisionStatus,
)

pytestmark = pytest.mark.django_db(transaction=True)

DOCUMENTS_URL = reverse("documents")
URL_URL = reverse("document-url")


@pytest.fixture(autouse=True)
def _clear_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture(autouse=True)
def _storage(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path / "media"
    settings.MEDIA_ROOT.mkdir(parents=True, exist_ok=True)
    return settings.MEDIA_ROOT


@pytest.fixture(autouse=True)
def _sync_tasks(monkeypatch):
    monkeypatch.setattr(
        run_ingestion_job, "delay", lambda job_id: ingestion.process_ingestion(job_id)
    )

    def _resume(job_id, run_id, approved, reservation_id=None):
        return ingestion.process_vision(job_id, run_id, approved)

    monkeypatch.setattr(resume_vision, "delay", _resume)


@pytest.fixture
def client():
    return APIClient()


@pytest.fixture
def user_a():
    user = User.objects.create_user(email="doc-a@test.com", username="doca", password="pass1234")
    ensure_account(user)
    return user


@pytest.fixture
def user_b():
    user = User.objects.create_user(email="doc-b@test.com", username="docb", password="pass1234")
    ensure_account(user)
    return user


def _make_pdf(text: str = "Newton Raphson method x = x - f(x)/f'(x)"):
    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((72, 72), text, fontsize=14)
    payload = document.tobytes()
    document.close()
    return payload


def _make_png(text: str = ""):
    image = Image.new("RGB", (900, 500), "white")
    if text:
        draw = ImageDraw.Draw(image)
        draw.text((40, 100), text, fill="black")
    output = io.BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()


def _make_unscanned_docx():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("word/document.xml", "<w:document/>")
        archive.writestr("word/vbaProject.bin", b"macro")
    return buffer.getvalue()


def _upload(client, *, name="notes.pdf", payload=None, **data):
    payload = payload if payload is not None else _make_pdf()
    upload = SimpleUploadedFile(name, payload, content_type="application/octet-stream")
    return client.post(DOCUMENTS_URL, {"file": upload, **data}, format="multipart")


def _auth(client, user):
    client.force_authenticate(user=user)


def test_pdf_upload_runs_stepwise_ingestion_and_extracts_text(client, user_a):
    _auth(client, user_a)
    response = _upload(client, name="calculus.pdf", title="Calculus Notes")
    assert response.status_code == 201, response.data
    data = response.data
    assert data["status"] == DocumentStatus.READY
    assert data["source_type"] == SourceType.UPLOAD
    assert data["title"] == "Calculus Notes"
    assert data["latest_job"]["status"] == JobStatus.COMPLETED
    assert data["latest_job"]["progress"] == 100
    steps = {step["key"]: step for step in data["latest_job"]["steps"]}
    assert steps["validate"]["status"] == StepStatus.COMPLETED
    assert steps["store"]["status"] == StepStatus.COMPLETED
    assert steps["extract"]["status"] == StepStatus.COMPLETED
    assert steps["ocr"]["status"] == StepStatus.SKIPPED
    assert steps["vision"]["status"] == StepStatus.SKIPPED
    assert steps["finalize"]["status"] == StepStatus.COMPLETED
    assert data["latest_extraction"]["status"] == ExtractionStatus.COMPLETED
    assert data["latest_extraction"]["page_count"] == 1
    assert data["page_count"] == 1

    document = Document.objects.get(pk=data["id"])
    assert document.current_version is not None
    assert document.current_version.kind == "pdf"
    assert document.current_version.page_count == 1
    assert get_document_storage().exists(document.current_version.file_key)

    pages_response = client.get(reverse("document-pages", args=[data["id"]]))
    assert pages_response.status_code == 200
    page = pages_response.data[0]
    assert page["page_number"] == 1
    assert "Newton Raphson" in page["text"]
    assert page["method"] == ExtractionMethod.NATIVE
    assert page["low_confidence"] is False
    assert page["image_url"].endswith("/pages/1/image/")

    progress = client.get(reverse("document-progress", args=[data["id"]]))
    assert progress.status_code == 200
    assert progress.data["document_status"] == DocumentStatus.READY
    assert progress.data["can_confirm_vision"] is False

    file_response = client.get(reverse("document-file", args=[data["id"]]))
    assert file_response.status_code == 200
    assert file_response["Content-Type"] == "application/pdf"
    b"".join(file_response.streaming_content)
    file_response.close()


def test_url_ingestion_cleans_html_and_refetch_unchanged(client, user_a, monkeypatch):
    _auth(client, user_a)
    calls = []

    def fake_fetch(url, *, etag="", last_modified=""):
        calls.append((url, etag, last_modified))
        if len(calls) == 1:
            return URLFetchResult(
                url=url,
                final_url=url,
                status_code=200,
                content_type="text/plain",
                filename="chapter.html.txt",
                title="Chapter 1: Limits",
                kind="text",
                text="Limits describe values a function approaches.",
                etag='"v1"',
                last_modified="Wed, 01 Jan 2026 00:00:00 GMT",
            )
        return URLFetchResult(
            url=url,
            final_url=url,
            status_code=304,
            etag='"v1"',
            last_modified="Wed, 01 Jan 2026 00:00:00 GMT",
            not_modified=True,
        )

    monkeypatch.setattr(ingestion, "fetch_url", fake_fetch)
    response = client.post(
        URL_URL,
        {"url": "https://example.com/chapter-1", "title": "", "scope": "personal"},
        format="json",
    )
    assert response.status_code == 201, response.data
    doc_id = response.data["id"]
    assert response.data["status"] == DocumentStatus.READY
    assert response.data["title"] == "Chapter 1: Limits"
    assert response.data["source_type"] == SourceType.URL
    assert response.data["current_version"]["etag"] == '"v1"'
    assert response.data["latest_job"]["status"] == JobStatus.COMPLETED

    pages = client.get(reverse("document-pages", args=[doc_id])).data
    assert "Limits describe" in pages[0]["text"]

    refetch = client.post(reverse("document-refetch", args=[doc_id]))
    assert refetch.status_code == 202, refetch.data
    assert calls[-1][1] == '"v1"'
    assert DocumentVersion.objects.filter(document_id=doc_id).count() == 1
    refreshed = Document.objects.get(pk=doc_id)
    assert refreshed.status == DocumentStatus.READY
    steps = {step["key"]: step for step in refreshed.jobs.first().steps}
    assert steps["fetch"]["detail"] == "Not modified (HTTP 304)"
    assert steps["extract"]["status"] == StepStatus.SKIPPED


def test_url_refetch_changed_creates_new_version_after_success(client, user_a, monkeypatch):
    _auth(client, user_a)
    counter = {"n": 0}

    def fake_fetch(url, *, etag="", last_modified=""):
        counter["n"] += 1
        return URLFetchResult(
            url=url,
            final_url=url,
            content_type="text/plain",
            filename="page.txt",
            kind="text",
            text=f"Revision {counter['n']} content for limits",
            etag=f'"v{counter["n"]}"',
        )

    monkeypatch.setattr(ingestion, "fetch_url", fake_fetch)
    created = client.post(URL_URL, {"url": "https://example.com/limits"}, format="json")
    assert created.status_code == 201
    doc_id = created.data["id"]
    refetched = client.post(reverse("document-refetch", args=[doc_id]))
    assert refetched.status_code == 202
    doc = Document.objects.get(pk=doc_id)
    assert doc.status == DocumentStatus.READY
    versions = list(doc.versions.order_by("version"))
    assert [item.version for item in versions] == [1, 2]
    assert doc.current_version_id == versions[1].id
    assert versions[1].is_current is True
    assert versions[0].is_current is False
    pages = client.get(reverse("document-pages", args=[doc_id])).data
    assert "Revision 2" in pages[0]["text"]


def test_url_validation_blocks_ssrf_and_credentials(client, user_a):
    _auth(client, user_a)
    for bad_url, code in [
        ("http://127.0.0.1/secret", "url_blocked"),
        ("http://localhost/admin", "url_blocked"),
        ("http://169.254.169.254/latest/meta-data/", "url_blocked"),
        ("ftp://example.com/file", "invalid_url"),
        ("https://user:pass@example.com/", "invalid_url"),
    ]:
        response = client.post(URL_URL, {"url": bad_url}, format="json")
        assert response.status_code == 400, (bad_url, response.data)
        assert response.data["code"] == code
    assert not Document.objects.exists()

    with pytest.raises(URLFetchError) as exc:
        validate_url("http://[::1]/")
    assert exc.value.code == "url_blocked"


def test_macro_document_is_rejected(client, user_a):
    _auth(client, user_a)
    response = _upload(
        client,
        name="assignment.docx",
        payload=_make_unscanned_docx(),
    )
    assert response.status_code == 400
    assert response.data["code"] == "macro_blocked"
    assert not Document.objects.exists()


def test_scanned_and_handwritten_image_triggers_vision_confirmation_and_decline(client, user_a):
    _auth(client, user_a)
    response = _upload(
        client,
        name="handwriting.png",
        payload=_make_png("HELLO 2026"),
        content_hint="handwriting",
    )
    assert response.status_code == 201, response.data
    data = response.data
    assert data["status"] == DocumentStatus.NEEDS_CONFIRMATION
    assert data["latest_job"]["status"] == JobStatus.AWAITING_CONFIRMATION
    assert data["can_confirm_vision"] is True
    steps = {step["key"]: step for step in data["latest_job"]["steps"]}
    assert steps["ocr"]["status"] == StepStatus.COMPLETED
    assert steps["vision"]["status"] == StepStatus.WAITING
    run = ExtractionRun.objects.get(pk=data["latest_extraction"]["id"])
    assert run.status == ExtractionStatus.AWAITING_CONFIRMATION
    assert run.vision_status == VisionStatus.PENDING
    assert any("handwriting" in item["reasons"] for item in run.vision_candidates)
    assert run.vision_estimate.get("pages") == 1

    pages_before = client.get(reverse("document-pages", args=[data["id"]])).data
    assert pages_before[0]["vision_recommended"] is True
    assert "handwriting" in pages_before[0]["vision_reason"]

    confirm_url = reverse("document-vision-confirm", args=[data["id"], run.pk])
    declined = client.post(confirm_url, {"approved": False}, format="json")
    assert declined.status_code == 202, declined.data
    assert declined.data["document_status"] == DocumentStatus.READY
    run.refresh_from_db()
    assert run.status == ExtractionStatus.COMPLETED
    assert run.vision_status == VisionStatus.DECLINED
    job = IngestionJob.objects.filter(document_id=data["id"]).first()
    assert job.status == JobStatus.COMPLETED
    assert job.progress == 100
    vision_step = next(step for step in job.steps if step["key"] == "vision")
    assert vision_step["status"] == StepStatus.SKIPPED
    assert not UsageRecord.objects.filter(user=user_a, task="vision_ocr").exists()


def test_low_confidence_ocr_is_marked_and_vision_approval_records_usage(client, user_a):
    seed_gateway(provider="mock")
    wallet = user_a.wallet
    wallet.free_credits = Decimal("500")
    wallet.save(update_fields=["free_credits"])
    _auth(client, user_a)

    response = _upload(
        client,
        name="blurry-photo.png",
        payload=_make_png(""),
        content_hint="handwriting",
    )
    assert response.status_code == 201, response.data
    doc_id = response.data["id"]
    run_id = response.data["latest_extraction"]["id"]
    assert response.data["status"] == DocumentStatus.NEEDS_CONFIRMATION
    run = ExtractionRun.objects.get(pk=run_id)
    assert run.vision_estimate["available"] is True
    assert Decimal(run.vision_estimate["estimated_credits"]) > 0
    assert run.vision_estimate["estimated_cost_bdt"]
    pages = client.get(reverse("document-pages", args=[doc_id])).data
    assert pages[0]["low_confidence"] is True

    confirm_url = reverse("document-vision-confirm", args=[doc_id, run_id])
    approved = client.post(confirm_url, {"approved": True}, format="json")
    assert approved.status_code == 202, approved.data
    assert approved.data["document_status"] == DocumentStatus.READY
    run.refresh_from_db()
    assert run.status == ExtractionStatus.COMPLETED
    assert run.vision_status == VisionStatus.COMPLETED
    assert run.vision_attempt == 1
    page = run.pages.get(page_number=1)
    assert page.method == ExtractionMethod.VISION
    assert page.low_confidence is False
    assert "Mock reply" in page.text
    assert UsageRecord.objects.filter(user=user_a, task="vision_ocr").exists()
    wallet.refresh_from_db()
    assert wallet.free_credits < Decimal("500")


def test_ownership_visibility_and_delete_cleanup(client, user_a, user_b):
    payload = b"Limits and derivatives study notes\nSecond line."
    _auth(client, user_a)
    created = _upload(client, name="notes.txt", payload=payload)
    assert created.status_code == 201
    doc_id = created.data["id"]
    document = Document.objects.get(pk=doc_id)
    stored_key = document.current_version.file_key

    _auth(client, user_b)
    assert client.get(reverse("document-detail", args=[doc_id])).status_code == 404
    assert client.get(DOCUMENTS_URL).data == []
    assert client.get(reverse("document-file", args=[doc_id])).status_code == 404
    assert client.post(reverse("document-retry", args=[doc_id])).status_code == 404

    _auth(client, user_a)
    updated = client.patch(
        reverse("document-detail", args=[doc_id]),
        {"visibility": "public", "title": "Public Notes"},
        format="json",
    )
    assert updated.status_code == 200, updated.data
    assert updated.data["visibility"] == Visibility.PUBLIC

    _auth(client, user_b)
    listed = client.get(DOCUMENTS_URL).data
    assert [item["id"] for item in listed] == [doc_id]
    assert client.get(reverse("document-detail", args=[doc_id])).status_code == 200
    assert client.get(reverse("document-file", args=[doc_id])).status_code == 200
    denied = client.patch(
        reverse("document-detail", args=[doc_id]), {"title": "Hijacked"}, format="json"
    )
    assert denied.status_code == 403
    assert client.delete(reverse("document-detail", args=[doc_id])).status_code == 403

    _auth(client, user_a)
    deleted = client.delete(reverse("document-detail", args=[doc_id]))
    assert deleted.status_code == 204
    assert not Document.objects.filter(pk=doc_id).exists()
    assert not get_document_storage().exists(stored_key)


def test_course_scope_requires_owned_course_and_filters(client, user_a, user_b):
    _auth(client, user_a)
    course_response = client.post(
        reverse("academic-courses"), {"name": "Physics 101"}, format="json"
    )
    assert course_response.status_code == 201
    course_id = course_response.data["id"]
    created = _upload(
        client,
        name="physics.txt",
        payload=b"Newton's first law of motion",
        course=course_id,
        scope="course",
    )
    assert created.status_code == 201, created.data
    assert created.data["scope"] == Scope.COURSE
    assert created.data["visibility"] == Visibility.COURSE
    assert created.data["course"] == course_id

    _auth(client, user_b)
    assert client.get(DOCUMENTS_URL).data == []
    other_course = client.post(
        reverse("academic-courses"), {"name": "Bob Course"}, format="json"
    ).data
    rejected = _upload(
        client,
        name="hijack.txt",
        payload=b"not allowed",
        course=other_course["id"],
    )
    assert rejected.status_code == 201
    denied_attach = _upload(
        client,
        name="hijack.txt",
        payload=b"not allowed",
        course=course_id,
        scope="course",
    )
    assert denied_attach.status_code == 403


def test_url_failure_marks_job_failed_and_retry_resumes(client, user_a, monkeypatch):
    _auth(client, user_a)
    attempts = {"n": 0}

    def fake_fetch(url, *, etag="", last_modified=""):
        attempts["n"] += 1
        if attempts["n"] == 1:
            raise URLFetchError("Temporary upstream failure.", code="url_fetch_failed")
        return URLFetchResult(
            url=url,
            final_url=url,
            content_type="text/plain",
            filename="retry.txt",
            kind="text",
            text="Recovered content after retry.",
        )

    monkeypatch.setattr(ingestion, "fetch_url", fake_fetch)
    created = client.post(URL_URL, {"url": "https://example.com/retry"}, format="json")
    assert created.status_code == 201
    doc_id = created.data["id"]
    document = Document.objects.get(pk=doc_id)
    assert document.status == DocumentStatus.FAILED
    job = document.jobs.first()
    assert job.status == JobStatus.FAILED
    assert job.attempt == 1
    failed_step = next(step for step in job.steps if step["key"] == "fetch")
    assert failed_step["status"] == StepStatus.FAILED
    assert "Temporary upstream failure" in failed_step["detail"]

    retried = client.post(reverse("document-retry", args=[doc_id]))
    assert retried.status_code == 202, retried.data
    assert retried.data["document_status"] == DocumentStatus.READY
    job.refresh_from_db()
    assert job.attempt == 2
    assert job.status == JobStatus.COMPLETED
    assert job.error == ""
    document.refresh_from_db()
    assert document.status == DocumentStatus.READY
    pages = client.get(reverse("document-pages", args=[doc_id])).data
    assert "Recovered content" in pages[0]["text"]
