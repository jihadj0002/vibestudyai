from django.urls import path

from . import views

urlpatterns = [
    path("", views.documents_view, name="documents"),
    path("url/", views.document_url_view, name="document-url"),
    path("<int:pk>/", views.document_detail_view, name="document-detail"),
    path("<int:pk>/progress/", views.document_progress_view, name="document-progress"),
    path("<int:pk>/retry/", views.document_retry_view, name="document-retry"),
    path("<int:pk>/refetch/", views.document_refetch_view, name="document-refetch"),
    path("<int:pk>/file/", views.document_file_view, name="document-file"),
    path("<int:pk>/pages/", views.document_pages_view, name="document-pages"),
    path(
        "<int:pk>/pages/<int:page_number>/image/",
        views.document_page_image_view,
        name="document-page-image",
    ),
    path(
        "<int:pk>/extractions/<int:run_id>/vision/",
        views.document_vision_confirm_view,
        name="document-vision-confirm",
    ),
]
