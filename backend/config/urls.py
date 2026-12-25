from django.contrib import admin
from django.urls import include, path

from core.views import health_view

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/health/", health_view, name="health"),
    path("api/v1/auth/", include("accounts.urls")),
    path("api/v1/academic/", include("academic.urls")),
]
