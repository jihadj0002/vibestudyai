from django.urls import path

from . import views

urlpatterns = [
    path("courses/", views.courses_view, name="academic-courses"),
    path("courses/<int:pk>/", views.course_detail_view, name="academic-course-detail"),
    path(
        "courses/<int:pk>/duplicate/",
        views.course_duplicate_view,
        name="academic-course-duplicate",
    ),
    path("courses/<int:pk>/topics/", views.course_topics_view, name="academic-course-topics"),
    path("topics/<int:pk>/", views.topic_detail_view, name="academic-topic-detail"),
    path(
        "topics/<int:pk>/prerequisites/",
        views.topic_prerequisites_view,
        name="academic-topic-prerequisites",
    ),
    path(
        "topics/<int:pk>/prerequisites/<int:prereq_pk>/",
        views.topic_prerequisite_delete_view,
        name="academic-topic-prerequisite-delete",
    ),
    path(
        "topics/<int:pk>/progress/",
        views.topic_progress_view,
        name="academic-topic-progress",
    ),
    path(
        "topics/<int:pk>/progress/undo/",
        views.topic_progress_undo_view,
        name="academic-topic-progress-undo",
    ),
    path("topic-links/", views.topic_links_view, name="academic-topic-links"),
    path("topic-links/<int:pk>/", views.topic_link_detail_view, name="academic-topic-link-detail"),
    path("catalogue/", views.catalogue_view, name="academic-catalogue"),
    path(
        "catalogue/<int:pk>/select/",
        views.catalogue_select_view,
        name="academic-catalogue-select",
    ),
]
