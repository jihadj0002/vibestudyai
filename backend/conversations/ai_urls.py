from django.urls import path

from . import views

urlpatterns = [
    path("chat/", views.ai_chat_view, name="ai-chat"),
    path("guest/chat/", views.guest_chat_view, name="ai-guest-chat"),
    path("stream/<int:pk>/", views.ai_stream_view, name="ai-stream"),
    path("messages/<int:pk>/stop/", views.ai_message_stop_view, name="ai-message-stop"),
]
