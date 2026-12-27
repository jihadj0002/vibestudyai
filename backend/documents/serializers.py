"""API representations for documents, versions, extraction pages and jobs."""

from __future__ import annotations

from django.urls import reverse
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from knowledge.models import ExtractedPage, ExtractionRun

from .models import Document, DocumentVersion, IngestionJob, Scope, Visibility

CONTENT_HINT_CHOICES = ("auto", "handwriting", "equation")


class DocumentVersionSerializer(serializers.ModelSerializer):
    file_url = serializers.SerializerMethodField()

    class Meta:
        model = DocumentVersion
        fields = (
            "id",
            "version",
            "source_type",
            "original_filename",
            "content_type",
            "kind",
            "size_bytes",
            "page_count",
            "source_url",
            "final_url",
            "sha256",
            "etag",
            "last_modified",
            "is_current",
            "fetched_at",
            "created_at",
            "file_url",
        )
        read_only_fields = fields

    def get_file_url(self, obj) -> str:
        return reverse("document-file", args=[obj.document_id])


class IngestionJobSerializer(serializers.ModelSerializer):
    version = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = IngestionJob
        fields = (
            "id",
            "version",
            "source_type",
            "status",
            "progress",
            "steps",
            "attempt",
            "max_attempts",
            "error",
            "started_at",
            "finished_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields


class ExtractionRunSerializer(serializers.ModelSerializer):
    version = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = ExtractionRun
        fields = (
            "id",
            "version",
            "status",
            "processing_version",
            "page_count",
            "average_confidence",
            "low_confidence_pages",
            "vision_candidates",
            "vision_estimate",
            "vision_status",
            "vision_attempt",
            "error",
            "started_at",
            "finished_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields


class ExtractedPageSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = ExtractedPage
        fields = (
            "id",
            "page_number",
            "text",
            "layout",
            "tables",
            "method",
            "confidence",
            "low_confidence",
            "vision_recommended",
            "vision_reason",
            "language",
            "processing_version",
            "metadata",
            "image_url",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields

    def get_image_url(self, obj) -> str:
        if not obj.image_key:
            return ""
        return reverse(
            "document-page-image",
            args=[obj.version.document_id, obj.page_number],
        )


class DocumentSerializer(serializers.ModelSerializer):
    owner = serializers.PrimaryKeyRelatedField(read_only=True)
    current_version = DocumentVersionSerializer(read_only=True)
    latest_job = serializers.SerializerMethodField()
    latest_extraction = serializers.SerializerMethodField()
    page_count = serializers.SerializerMethodField()
    low_confidence_pages = serializers.SerializerMethodField()
    can_confirm_vision = serializers.SerializerMethodField()

    class Meta:
        model = Document
        fields = (
            "id",
            "uuid",
            "owner",
            "title",
            "course",
            "conversation",
            "source_type",
            "source_url",
            "visibility",
            "scope",
            "status",
            "current_version",
            "latest_job",
            "latest_extraction",
            "page_count",
            "low_confidence_pages",
            "can_confirm_vision",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields

    def _latest_job(self, obj):
        cache = self.context.setdefault("_latest_job_cache", {})
        if obj.pk not in cache:
            cache[obj.pk] = obj.jobs.order_by("-created_at", "-id").first()
        return cache[obj.pk]

    def _latest_extraction(self, obj):
        cache = self.context.setdefault("_latest_extraction_cache", {})
        if obj.pk not in cache:
            cache[obj.pk] = (
                ExtractionRun.objects.filter(document=obj).order_by("-created_at", "-id").first()
            )
        return cache[obj.pk]

    @extend_schema_field(IngestionJobSerializer(allow_null=True))
    def get_latest_job(self, obj):
        job = self._latest_job(obj)
        if job is None:
            return None
        return IngestionJobSerializer(job, context=self.context).data

    @extend_schema_field(ExtractionRunSerializer(allow_null=True))
    def get_latest_extraction(self, obj):
        run = self._latest_extraction(obj)
        if run is None:
            return None
        return ExtractionRunSerializer(run, context=self.context).data

    def get_page_count(self, obj) -> int:
        run = self._latest_extraction(obj)
        if run is not None and run.page_count:
            return run.page_count
        version = obj.current_version
        return int(version.page_count or 0) if version is not None else 0

    def get_low_confidence_pages(self, obj) -> int:
        run = self._latest_extraction(obj)
        return int(run.low_confidence_pages or 0) if run is not None else 0

    def get_can_confirm_vision(self, obj) -> bool:
        run = self._latest_extraction(obj)
        job = self._latest_job(obj)
        return bool(
            run is not None
            and job is not None
            and run.status == "awaiting_confirmation"
            and job.status == "awaiting_confirmation"
        )


class DocumentDetailSerializer(DocumentSerializer):
    versions = DocumentVersionSerializer(many=True, read_only=True)

    class Meta(DocumentSerializer.Meta):
        fields = (*DocumentSerializer.Meta.fields, "versions")
        read_only_fields = fields


class IngestionProgressSerializer(serializers.Serializer):
    document_status = serializers.CharField()
    job = IngestionJobSerializer(allow_null=True)
    extraction = ExtractionRunSerializer(allow_null=True)
    can_confirm_vision = serializers.BooleanField()


class DocumentUploadSerializer(serializers.Serializer):
    file = serializers.FileField()
    title = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    course = serializers.IntegerField(required=False, allow_null=True)
    conversation = serializers.IntegerField(required=False, allow_null=True)
    visibility = serializers.ChoiceField(
        choices=Visibility.choices, required=False, allow_blank=True
    )
    scope = serializers.ChoiceField(choices=Scope.choices, required=False, allow_blank=True)
    content_hint = serializers.ChoiceField(
        choices=CONTENT_HINT_CHOICES, required=False, default="auto"
    )


class DocumentUrlCreateSerializer(serializers.Serializer):
    url = serializers.URLField(max_length=2048)
    title = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    course = serializers.IntegerField(required=False, allow_null=True)
    conversation = serializers.IntegerField(required=False, allow_null=True)
    visibility = serializers.ChoiceField(
        choices=Visibility.choices, required=False, allow_blank=True
    )
    scope = serializers.ChoiceField(choices=Scope.choices, required=False, allow_blank=True)
    content_hint = serializers.ChoiceField(
        choices=CONTENT_HINT_CHOICES, required=False, default="auto"
    )


class DocumentUpdateSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=255, required=False)
    course = serializers.IntegerField(required=False, allow_null=True)
    conversation = serializers.IntegerField(required=False, allow_null=True)
    visibility = serializers.ChoiceField(choices=Visibility.choices, required=False)
    scope = serializers.ChoiceField(choices=Scope.choices, required=False)


class VisionConfirmSerializer(serializers.Serializer):
    approved = serializers.BooleanField()
