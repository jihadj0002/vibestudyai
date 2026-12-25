from django.urls import path

from . import views

urlpatterns = [
    path("", views.conversations_view, name="conversation-list"),
    path("<int:pk>/", views.conversation_detail_view, name="conversation-detail"),
]
