"""Document upload, URL ingestion, progress, pages and vision-review APIs."""

from __future__ import annotations

import mimetypes
from pathlib import Path

from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import FileResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from billing.models import InsufficientCredits
from knowledge.models import ExtractedPage, ExtractionRun
from knowledge.vision import VisionUnavailable

from .ingestion import confirm_vision
from .models import Document
from .serializers import (
    DocumentDetailSerializer,
    DocumentSerializer,
    DocumentUpdateSerializer,
    DocumentUploadSerializer,
    DocumentUrlCreateSerializer,
    ExtractedPageSerializer,
    IngestionProgressSerializer,
    VisionConfirmSerializer,
)
from .services import (
    DocumentPermissionError,
    DocumentStateError,
    _resolve_scope,
    create_refetch_job,
    create_upload_document,
    create_url_document,
    delete_document,
    enqueue_ingestion,
    latest_extraction,
    latest_job,
    retry_job,
)
from .storage import StorageError, get_document_storage
from .url_fetch import URLFetchError
from .validation import DocumentValidationError


def _error(detail: str, *, code: str = "", status_code: int = status.HTTP_400_BAD_REQUEST):
    payload = {"detail": detail}
    if code:
        payload["code"] = code
    return Response(payload, status=status_code)


def _service_error(exc: Exception):
    if isinstance(exc, DocumentValidationError):
        return _error(exc.message, code=exc.code, status_code=status.HTTP_400_BAD_REQUEST)
    if isinstance(exc, URLFetchError):
        return _error(exc.message, code=exc.code, status_code=status.HTTP_400_BAD_REQUEST)
    if isinstance(exc, DocumentPermissionError):
        return _error(str(exc), code="permission_denied", status_code=status.HTTP_403_FORBIDDEN)
    if isinstance(exc, DocumentStateError):
        return _error(str(exc), code="invalid_state", status_code=status.HTTP_409_CONFLICT)
    if isinstance(exc, StorageError):
        return _error(
            str(exc), code="storage_unavailable", status_code=status.HTTP_503_SERVICE_UNAVAILABLE
        )
    if isinstance(exc, InsufficientCredits):
        return Response(
            {
                "detail": str(exc),
                "code": "insufficient_credits",
                "required": str(getattr(exc, "required", "")),
                "available": str(getattr(exc, "available", "")),
            },
            status=status.HTTP_402_PAYMENT_REQUIRED,
        )
    if isinstance(exc, VisionUnavailable):
        return _error(str(exc), code="vision_unavailable", status_code=status.HTTP_400_BAD_REQUEST)
    if isinstance(exc, DjangoValidationError):
        messages = list(getattr(exc, "messages", [])) or [str(exc)]
        return Response(
            {
                "detail": messages[0] if len(messages) == 1 else "; ".join(messages),
                "code": "validation_error",
                "errors": getattr(exc, "message_dict", {}),
            },
            status=status.HTTP_400_BAD_REQUEST,
        )
    return None


def _visible_document(user, pk: int):
    return (
        Document.objects.visible_to(user)
        .select_related("owner", "course", "conversation", "current_version")
        .filter(pk=pk)
        .first()
    )


def _progress_payload(document: Document) -> dict:
    job = latest_job(document)
    run = latest_extraction(document)
    return {
        "document_status": document.status,
        "job": job,
        "extraction": run,
        "can_confirm_vision": bool(
            run is not None
            and job is not None
            and run.status == "awaiting_confirmation"
            and job.status == "awaiting_confirmation"
        ),
    }


def _progress_response(document: Document, *, status_code: int = status.HTTP_200_OK):
    document.refresh_from_db()
    payload = _progress_payload(document)
    data = IngestionProgressSerializer(payload).data
    data["document_id"] = document.pk
    data["document_status"] = document.status
    data["can_confirm_vision"] = payload["can_confirm_vision"]
    return Response(data, status=status_code)


def _read_uploaded_file(uploaded) -> bytes:
    uploaded.seek(0)
    data = uploaded.read()
    uploaded.seek(0)
    return data


def _parse_int(value):
    if value in (None, ""):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


@extend_schema(
    methods=["GET"],
    operation_id="documents_list",
    parameters=[
        OpenApiParameter("course", int, description="Filter by course id."),
        OpenApiParameter("conversation", int, description="Filter by conversation id."),
        OpenApiParameter("scope", str, description="personal, course or conversation."),
        OpenApiParameter("status", str, description="Document status."),
        OpenApiParameter("source_type", str, description="upload or url."),
        OpenApiParameter("visibility", str, description="private, course or public."),
        OpenApiParameter("q", str, description="Search title or source URL."),
    ],
    responses=DocumentSerializer(many=True),
)
@extend_schema(
    methods=["POST"],
    operation_id="documents_upload",
    request=DocumentUploadSerializer,
    responses={201: DocumentSerializer},
)
@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def documents_view(request):
    if request.method == "GET":
        queryset = Document.objects.visible_to(request.user).select_related(
            "owner", "course", "conversation", "current_version"
        )
        course_id = _parse_int(request.query_params.get("course"))
        conversation_id = _parse_int(request.query_params.get("conversation"))
        if course_id is not None:
            queryset = queryset.filter(course_id=course_id)
        if conversation_id is not None:
            queryset = queryset.filter(conversation_id=conversation_id)
        for field in ("scope", "status", "source_type", "visibility"):
            value = (request.query_params.get(field) or "").strip()
            if value:
                queryset = queryset.filter(**{field: value})
        query = (request.query_params.get("q") or "").strip()
        if query:
            from django.db.models import Q

            queryset = queryset.filter(Q(title__icontains=query) | Q(source_url__icontains=query))
        serializer = DocumentSerializer(
            queryset,
            many=True,
            context={"request": request},
        )
        return Response(serializer.data)

    serializer = DocumentUploadSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    uploaded = data["file"]
    file_bytes = _read_uploaded_file(uploaded)
    try:
        document, job = create_upload_document(
            request.user,
            file_bytes=file_bytes,
            filename=uploaded.name or "upload",
            content_type=getattr(uploaded, "content_type", "") or "",
            title=data.get("title") or "",
            course_id=data.get("course"),
            conversation_id=data.get("conversation"),
            visibility=data.get("visibility"),
            scope=data.get("scope"),
            content_hint=data.get("content_hint") or "auto",
        )
    except Exception as exc:
        response = _service_error(exc)
        if response is not None:
            return response
        raise
    try:
        enqueue_ingestion(job)
    except Exception as exc:
        return _error(
            f"The document was saved but could not be queued: {exc}",
            code="queue_unavailable",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    document.refresh_from_db()
    return Response(
        DocumentSerializer(document, context={"request": request}).data,
        status=status.HTTP_201_CREATED,
    )


@extend_schema(
    operation_id="documents_create_url",
    request=DocumentUrlCreateSerializer,
    responses={201: DocumentSerializer},
)
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def document_url_view(request):
    serializer = DocumentUrlCreateSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    try:
        document, job = create_url_document(
            request.user,
            url=data["url"],
            title=data.get("title") or "",
            course_id=data.get("course"),
            conversation_id=data.get("conversation"),
            visibility=data.get("visibility"),
            scope=data.get("scope"),
            content_hint=data.get("content_hint") or "auto",
        )
    except Exception as exc:
        response = _service_error(exc)
        if response is not None:
            return response
        raise
    try:
        enqueue_ingestion(job)
    except Exception as exc:
        return _error(
            f"The URL source was saved but could not be queued: {exc}",
            code="queue_unavailable",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    document.refresh_from_db()
    return Response(
        DocumentSerializer(document, context={"request": request}).data,
        status=status.HTTP_201_CREATED,
    )


@extend_schema(
    methods=["GET"],
    operation_id="documents_retrieve",
    responses=DocumentDetailSerializer,
)
@extend_schema(
    methods=["PATCH"],
    request=DocumentUpdateSerializer,
    responses=DocumentDetailSerializer,
)
@extend_schema(
    methods=["DELETE"],
    responses={204: OpenApiResponse(description="Document deleted.")},
)
@api_view(["GET", "PATCH", "DELETE"])
@permission_classes([IsAuthenticated])
def document_detail_view(request, pk: int):
    document = _visible_document(request.user, pk)
    if document is None:
        return _error("Not found.", status_code=status.HTTP_404_NOT_FOUND)
    if request.method == "GET":
        return Response(DocumentDetailSerializer(document, context={"request": request}).data)
    if document.owner_id != request.user.id:
        return _error(
            "Only the document owner can modify this document.",
            code="permission_denied",
            status_code=status.HTTP_403_FORBIDDEN,
        )
    if request.method == "DELETE":
        delete_document(document)
        return Response(status=status.HTTP_204_NO_CONTENT)

    serializer = DocumentUpdateSerializer(data=request.data, partial=True)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    try:
        title = data.get("title", document.title)
        if not str(title).strip():
            return _error("Title cannot be blank.", code="validation_error")
        course_id = data["course"] if "course" in data else document.course_id
        conversation_id = (
            data["conversation"] if "conversation" in data else document.conversation_id
        )
        scope = data.get("scope", document.scope)
        visibility = data.get("visibility", document.visibility)
        course, conversation, resolved_scope, resolved_visibility = _resolve_scope(
            request.user,
            course_id=course_id,
            conversation_id=conversation_id,
            scope=scope,
            visibility=visibility,
        )
        document.title = " ".join(str(title).split())[:255]
        document.course = course
        document.conversation = conversation
        document.scope = resolved_scope
        document.visibility = resolved_visibility
        document.full_clean()
        document.save()
    except Exception as exc:
        response = _service_error(exc)
        if response is not None:
            return response
        raise
    return Response(DocumentDetailSerializer(document, context={"request": request}).data)


@extend_schema(operation_id="documents_progress", responses=IngestionProgressSerializer)
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def document_progress_view(request, pk: int):
    document = _visible_document(request.user, pk)
    if document is None:
        return _error("Not found.", status_code=status.HTTP_404_NOT_FOUND)
    return _progress_response(document)


@extend_schema(
    operation_id="documents_retry",
    request=None,
    responses={202: IngestionProgressSerializer},
)
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def document_retry_view(request, pk: int):
    document = _visible_document(request.user, pk)
    if document is None:
        return _error("Not found.", status_code=status.HTTP_404_NOT_FOUND)
    try:
        job = retry_job(request.user, document)
        enqueue_ingestion(job)
    except Exception as exc:
        response = _service_error(exc)
        if response is not None:
            return response
        raise
    return _progress_response(document, status_code=status.HTTP_202_ACCEPTED)


@extend_schema(
    operation_id="documents_refetch",
    request=None,
    responses={202: IngestionProgressSerializer},
)
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def document_refetch_view(request, pk: int):
    document = _visible_document(request.user, pk)
    if document is None:
        return _error("Not found.", status_code=status.HTTP_404_NOT_FOUND)
    try:
        job = create_refetch_job(request.user, document)
        enqueue_ingestion(job)
    except Exception as exc:
        response = _service_error(exc)
        if response is not None:
            return response
        raise
    return _progress_response(document, status_code=status.HTTP_202_ACCEPTED)


@extend_schema(
    operation_id="documents_file",
    parameters=[
        OpenApiParameter("download", bool, description="Serve as an attachment instead of inline.")
    ],
    responses={200: OpenApiTypes.BINARY},
)
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def document_file_view(request, pk: int):
    document = _visible_document(request.user, pk)
    if document is None:
        return _error("Not found.", status_code=status.HTTP_404_NOT_FOUND)
    version = document.current_version
    if version is None or not version.file_key:
        return _error(
            "No file is available for this document yet.", status_code=status.HTTP_404_NOT_FOUND
        )
    storage = get_document_storage()
    try:
        handle = storage.open(version.file_key, "rb")
    except Exception:
        return _error("The stored file could not be opened.", status_code=status.HTTP_404_NOT_FOUND)
    download = str(request.query_params.get("download") or "").lower() in {"1", "true", "yes"}
    filename = version.original_filename or f"document-{version.version}"
    content_type = version.content_type or "application/octet-stream"
    return FileResponse(
        handle,
        as_attachment=download,
        filename=filename,
        content_type=content_type,
    )


@extend_schema(
    operation_id="documents_pages",
    parameters=[
        OpenApiParameter("run", int, description="Extraction run id (defaults to latest).")
    ],
    responses=ExtractedPageSerializer(many=True),
)
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def document_pages_view(request, pk: int):
    document = _visible_document(request.user, pk)
    if document is None:
        return _error("Not found.", status_code=status.HTTP_404_NOT_FOUND)
    run_id = _parse_int(request.query_params.get("run"))
    if run_id is not None:
        run = ExtractionRun.objects.filter(pk=run_id, document=document).first()
    else:
        run = latest_extraction(document)
    if run is None:
        return _error(
            "This document has no extracted pages yet.", status_code=status.HTTP_404_NOT_FOUND
        )
    pages = (
        ExtractedPage.objects.filter(run=run)
        .select_related("version")
        .order_by("page_number", "id")
    )
    return Response(ExtractedPageSerializer(pages, many=True, context={"request": request}).data)


@extend_schema(
    operation_id="documents_page_image",
    parameters=[
        OpenApiParameter("run", int, description="Extraction run id (defaults to latest).")
    ],
    responses={200: OpenApiTypes.BINARY},
)
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def document_page_image_view(request, pk: int, page_number: int):
    document = _visible_document(request.user, pk)
    if document is None:
        return _error("Not found.", status_code=status.HTTP_404_NOT_FOUND)
    run_id = _parse_int(request.query_params.get("run"))
    if run_id is not None:
        run = ExtractionRun.objects.filter(pk=run_id, document=document).first()
    else:
        run = latest_extraction(document)
    if run is None:
        return _error(
            "This document has no extracted pages yet.", status_code=status.HTTP_404_NOT_FOUND
        )
    page = ExtractedPage.objects.filter(run=run, page_number=page_number).first()
    if page is None or not page.image_key:
        return _error("Page image not found.", status_code=status.HTTP_404_NOT_FOUND)
    storage = get_document_storage()
    try:
        handle = storage.open(page.image_key, "rb")
    except Exception:
        return _error("The page image could not be opened.", status_code=status.HTTP_404_NOT_FOUND)
    extension = Path(page.image_key).suffix or ".png"
    content_type = mimetypes.guess_type(f"page{extension}")[0] or "application/octet-stream"
    return FileResponse(
        handle, content_type=content_type, filename=f"page-{page.page_number}{extension}"
    )


@extend_schema(
    operation_id="documents_vision_confirm",
    request=VisionConfirmSerializer,
    responses={202: IngestionProgressSerializer},
)
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def document_vision_confirm_view(request, pk: int, run_id: int):
    document = _visible_document(request.user, pk)
    if document is None:
        return _error("Not found.", status_code=status.HTTP_404_NOT_FOUND)
    serializer = VisionConfirmSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    approved = serializer.validated_data["approved"]
    try:
        confirm_vision(request.user, document, run_id, approved)
    except Exception as exc:
        response = _service_error(exc)
        if response is not None:
            return response
        raise
    return _progress_response(document, status_code=status.HTTP_202_ACCEPTED)
