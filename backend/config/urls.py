from django.contrib import admin
from django.urls import path

from core.views import health_view

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/health/", health_view, name="health"),
]
