from django.contrib import admin

from .models import Document, DocumentVersion, IngestionJob


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ("title", "owner", "source_type", "scope", "visibility", "status", "updated_at")
    list_filter = ("source_type", "scope", "visibility", "status")
    search_fields = ("title", "source_url")
    raw_id_fields = ("owner", "course", "conversation", "current_version")
    readonly_fields = ("uuid", "created_at", "updated_at")


@admin.register(DocumentVersion)
class DocumentVersionAdmin(admin.ModelAdmin):
    list_display = ("document", "version", "source_type", "kind", "size_bytes", "is_current")
    list_filter = ("source_type", "kind", "is_current")
    raw_id_fields = ("document",)
    readonly_fields = ("created_at", "fetched_at", "sha256")


@admin.register(IngestionJob)
class IngestionJobAdmin(admin.ModelAdmin):
    list_display = ("document", "source_type", "status", "progress", "attempt", "created_at")
    list_filter = ("source_type", "status")
    raw_id_fields = ("document", "version")
    readonly_fields = ("created_at", "updated_at", "started_at", "finished_at", "celery_task_id")
