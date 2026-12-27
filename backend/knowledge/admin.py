from django.contrib import admin

from .models import ExtractedPage, ExtractionRun


@admin.register(ExtractionRun)
class ExtractionRunAdmin(admin.ModelAdmin):
    list_display = (
        "document",
        "version",
        "status",
        "vision_status",
        "page_count",
        "low_confidence_pages",
        "created_at",
    )
    list_filter = ("status", "vision_status")
    raw_id_fields = ("document", "version")
    readonly_fields = ("created_at", "updated_at", "started_at", "finished_at")


@admin.register(ExtractedPage)
class ExtractedPageAdmin(admin.ModelAdmin):
    list_display = ("run", "page_number", "method", "confidence", "low_confidence", "language")
    list_filter = ("method", "low_confidence", "language")
    raw_id_fields = ("run", "version")
    readonly_fields = ("created_at", "updated_at")
