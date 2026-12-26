from django.urls import path

from . import views

urlpatterns = [
    path("", views.conversations_view, name="conversation-list"),
    path("folders/", views.conversation_folders_view, name="conversation-folder-list"),
    path(
        "folders/<int:pk>/",
        views.conversation_folder_detail_view,
        name="conversation-folder-detail",
    ),
    path("collections/", views.collections_view, name="collection-list"),
    path("collections/<int:pk>/", views.collection_detail_view, name="collection-detail"),
    path("notes/", views.notes_view, name="note-list"),
    path("notes/<int:pk>/", views.note_detail_view, name="note-detail"),
    path("messages/<int:pk>/bookmark/", views.message_bookmark_view, name="message-bookmark"),
    path("messages/<int:pk>/rate/", views.message_rate_view, name="message-rate"),
    path("messages/<int:pk>/report/", views.message_report_view, name="message-report"),
    path("messages/<int:pk>/notes/", views.message_notes_view, name="message-notes"),
    path("messages/<int:pk>/collect/", views.message_collect_view, name="message-collect"),
    path("<int:pk>/", views.conversation_detail_view, name="conversation-detail"),
]
