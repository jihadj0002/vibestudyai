from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from core.views import health_view

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/health/", health_view, name="health"),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="docs"),
    path("api/v1/auth/", include("accounts.urls")),
    path("api/v1/academic/", include("academic.urls")),
    path("api/v1/conversations/", include("conversations.urls")),
    path("api/v1/ai/", include("conversations.ai_urls")),
    path("api/v1/billing/", include("billing.urls")),
    path("api/v1/documents/", include("documents.urls")),
]
