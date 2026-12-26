from django.db.models import Q
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import (
    Course,
    CourseTopic,
    CrossCourseTopicLink,
    StudentCourse,
    TopicPrerequisite,
)
from .serializers import (
    CatalogueSelectionSerializer,
    CourseDetailSerializer,
    CourseDuplicateSerializer,
    CourseSerializer,
    CrossCourseTopicLinkSerializer,
    TopicDetailSerializer,
    TopicPrerequisiteSerializer,
    TopicProgressPayloadSerializer,
    TopicProgressUpdateSerializer,
    TopicRowSerializer,
    TopicSerializer,
    progress_payload,
)
from .services import duplicate_course, set_topic_status, topic_rows, undo_last_status


def _not_found():
    return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)


def _visible_course(user, pk: int):
    course = Course.objects.visible_to(user).filter(pk=pk).first()
    if course is None:
        return None, _not_found()
    return course, None


def _owner_course(user, pk: int):
    course = Course.objects.filter(pk=pk).first()
    if course is None:
        return None, _not_found()
    if not (course.owner_id == user.id or course.is_catalogue):
        return None, _not_found()
    if course.owner_id != user.id:
        return None, Response(
            {"detail": "Only the course owner can modify this course."},
            status=status.HTTP_403_FORBIDDEN,
        )
    return course, None


def _visible_topic(user, pk: int):
    topic = CourseTopic.objects.visible_to(user).select_related("course").filter(pk=pk).first()
    if topic is None:
        return None, _not_found()
    return topic, None


def _owner_topic(user, pk: int):
    topic, err = _visible_topic(user, pk)
    if err is not None:
        return None, err
    if topic.course.owner_id != user.id:
        return None, Response(
            {"detail": "Only the course owner can modify topics."},
            status=status.HTTP_403_FORBIDDEN,
        )
    return topic, None


# --- Courses ---


@extend_schema(
    methods=["GET"],
    operation_id="academic_courses_list",
    responses=CourseSerializer(many=True),
)
@extend_schema(
    methods=["POST"],
    operation_id="academic_courses_create",
    request=CourseSerializer,
    responses={201: CourseSerializer},
)
@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def courses_view(request):
    user = request.user
    if request.method == "POST":
        serializer = CourseSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        course = serializer.save()
        return Response(
            CourseSerializer(course, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )

    selected_ids = set(StudentCourse.objects.filter(user=user).values_list("course_id", flat=True))
    queryset = (
        Course.objects.visible_to(user)
        .filter(Q(owner=user) | Q(pk__in=selected_ids))
        .distinct()
        .order_by("name", "id")
    )
    context = {"request": request, "selected_ids": selected_ids}
    return Response(CourseSerializer(queryset, many=True, context=context).data)


@extend_schema(
    methods=["GET"],
    operation_id="academic_courses_retrieve",
    responses=CourseDetailSerializer,
)
@extend_schema(
    methods=["PATCH"],
    request=CourseSerializer,
    responses=CourseSerializer,
)
@extend_schema(
    methods=["DELETE"],
    responses={204: OpenApiResponse(description="Course deleted.")},
)
@api_view(["GET", "PATCH", "DELETE"])
@permission_classes([IsAuthenticated])
def course_detail_view(request, pk: int):
    user = request.user
    if request.method == "GET":
        course, err = _visible_course(user, pk)
        if err is not None:
            return err
        return Response(CourseDetailSerializer(course, context={"request": request}).data)

    course, err = _owner_course(user, pk)
    if err is not None:
        return err
    if request.method == "DELETE":
        course.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    serializer = CourseSerializer(
        course, data=request.data, partial=True, context={"request": request}
    )
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(CourseSerializer(course, context={"request": request}).data)


@extend_schema(request=None, responses={201: CourseDuplicateSerializer})
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def course_duplicate_view(request, pk: int):
    course, err = _visible_course(request.user, pk)
    if err is not None:
        return err
    new_name = request.data.get("name") or None
    copied = duplicate_course(course, request.user, new_name=new_name)
    data = dict(CourseSerializer(copied, context={"request": request}).data)
    data["topics_cloned"] = copied.topics.count()
    return Response(data, status=status.HTTP_201_CREATED)


# --- Topics ---


@extend_schema(methods=["GET"], responses=TopicRowSerializer(many=True))
@extend_schema(
    methods=["POST"],
    request=TopicSerializer,
    responses={201: TopicSerializer},
)
@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def course_topics_view(request, pk: int):
    user = request.user
    if request.method == "GET":
        course, err = _visible_course(user, pk)
        if err is not None:
            return err
        return Response(topic_rows(user, course))
    course, err = _owner_course(user, pk)
    if err is not None:
        return err
    serializer = TopicSerializer(data=request.data, context={"request": request, "course": course})
    serializer.is_valid(raise_exception=True)
    topic = serializer.save(course=course)
    return Response(
        TopicSerializer(topic, context={"request": request, "course": course}).data,
        status=status.HTTP_201_CREATED,
    )


@extend_schema(methods=["GET"], responses=TopicDetailSerializer)
@extend_schema(
    methods=["PATCH"],
    request=TopicSerializer,
    responses=TopicSerializer,
)
@extend_schema(
    methods=["DELETE"],
    responses={204: OpenApiResponse(description="Topic deleted.")},
)
@api_view(["GET", "PATCH", "DELETE"])
@permission_classes([IsAuthenticated])
def topic_detail_view(request, pk: int):
    user = request.user
    if request.method == "GET":
        topic, err = _visible_topic(user, pk)
        if err is not None:
            return err
        data = dict(TopicSerializer(topic, context={"request": request}).data)
        data["progress"] = progress_payload(user, topic)
        data["prerequisites"] = list(
            TopicPrerequisite.objects.filter(topic=topic).values_list("prerequisite_id", flat=True)
        )
        return Response(data)

    topic, err = _owner_topic(user, pk)
    if err is not None:
        return err
    if request.method == "DELETE":
        topic.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    serializer = TopicSerializer(
        topic,
        data=request.data,
        partial=True,
        context={"request": request, "course": topic.course},
    )
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(serializer.data)


# --- Topic prerequisites ---


@extend_schema(methods=["GET"], responses=TopicPrerequisiteSerializer(many=True))
@extend_schema(
    methods=["POST"],
    request=TopicPrerequisiteSerializer,
    responses={201: TopicPrerequisiteSerializer},
)
@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def topic_prerequisites_view(request, pk: int):
    user = request.user
    if request.method == "GET":
        topic, err = _visible_topic(user, pk)
        if err is not None:
            return err
        links = TopicPrerequisite.objects.filter(topic=topic).order_by("id")
        return Response(TopicPrerequisiteSerializer(links, many=True).data)

    topic, err = _owner_topic(user, pk)
    if err is not None:
        return err
    serializer = TopicPrerequisiteSerializer(
        data=request.data, context={"request": request, "topic": topic}
    )
    serializer.is_valid(raise_exception=True)
    link = serializer.save(topic=topic)
    return Response(
        TopicPrerequisiteSerializer(link, context={"request": request}).data,
        status=status.HTTP_201_CREATED,
    )


@extend_schema(responses={204: OpenApiResponse(description="Prerequisite removed.")})
@api_view(["DELETE"])
@permission_classes([IsAuthenticated])
def topic_prerequisite_delete_view(request, pk: int, prereq_pk: int):
    topic, err = _owner_topic(request.user, pk)
    if err is not None:
        return err
    link = TopicPrerequisite.objects.filter(pk=prereq_pk, topic=topic).first()
    if link is None:
        return _not_found()
    link.delete()
    return Response(status=status.HTTP_204_NO_CONTENT)


# --- Per-student progress ---


@extend_schema(methods=["GET"], responses=TopicProgressPayloadSerializer)
@extend_schema(
    methods=["POST"],
    request=TopicProgressUpdateSerializer,
    responses=TopicProgressPayloadSerializer,
)
@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def topic_progress_view(request, pk: int):
    user = request.user
    topic, err = _visible_topic(user, pk)
    if err is not None:
        return err
    if request.method == "GET":
        return Response(progress_payload(user, topic))
    serializer = TopicProgressUpdateSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    set_topic_status(
        user,
        topic,
        serializer.validated_data["status"],
        confidence=serializer.validated_data.get("confidence"),
        note=serializer.validated_data.get("note", ""),
    )
    return Response(progress_payload(user, topic))


@extend_schema(
    request=None,
    responses={
        200: TopicProgressPayloadSerializer,
        400: OpenApiResponse(description="Nothing to undo."),
    },
)
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def topic_progress_undo_view(request, pk: int):
    user = request.user
    topic, err = _visible_topic(user, pk)
    if err is not None:
        return err
    _, event = undo_last_status(user, topic)
    if event is None:
        return Response({"detail": "Nothing to undo."}, status=status.HTTP_400_BAD_REQUEST)
    return Response(progress_payload(user, topic))


# --- Cross-course topic links ---


@extend_schema(methods=["GET"], responses=CrossCourseTopicLinkSerializer(many=True))
@extend_schema(
    methods=["POST"],
    request=CrossCourseTopicLinkSerializer,
    responses={201: CrossCourseTopicLinkSerializer},
)
@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def topic_links_view(request):
    user = request.user
    if request.method == "GET":
        links = CrossCourseTopicLink.objects.for_user(user).select_related("from_topic", "to_topic")
        return Response(CrossCourseTopicLinkSerializer(links, many=True).data)
    serializer = CrossCourseTopicLinkSerializer(data=request.data, context={"request": request})
    serializer.is_valid(raise_exception=True)
    serializer.save(owner=user)
    return Response(serializer.data, status=status.HTTP_201_CREATED)


@extend_schema(responses={204: OpenApiResponse(description="Topic link deleted.")})
@api_view(["DELETE"])
@permission_classes([IsAuthenticated])
def topic_link_detail_view(request, pk: int):
    link = CrossCourseTopicLink.objects.for_user(request.user).filter(pk=pk).first()
    if link is None:
        return _not_found()
    link.delete()
    return Response(status=status.HTTP_204_NO_CONTENT)


# --- Catalogue selection ---


@extend_schema(
    parameters=[
        OpenApiParameter("q", str, description="Search catalogue courses by name or code."),
    ],
    responses=CourseSerializer(many=True),
)
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def catalogue_view(request):
    user = request.user
    queryset = Course.objects.filter(is_catalogue=True, owner__isnull=True)
    query = (request.query_params.get("q") or "").strip()
    if query:
        queryset = queryset.filter(Q(name__icontains=query) | Q(code__icontains=query))
    queryset = queryset.order_by("name", "id")
    selected_ids = set(
        StudentCourse.objects.filter(user=user, course__is_catalogue=True).values_list(
            "course_id", flat=True
        )
    )
    context = {"request": request, "selected_ids": selected_ids}
    return Response(CourseSerializer(queryset, many=True, context=context).data)


@extend_schema(
    methods=["POST"],
    request=None,
    responses=CatalogueSelectionSerializer,
)
@extend_schema(
    methods=["DELETE"],
    request=None,
    responses=CatalogueSelectionSerializer,
)
@api_view(["POST", "DELETE"])
@permission_classes([IsAuthenticated])
def catalogue_select_view(request, pk: int):
    course = Course.objects.filter(pk=pk, is_catalogue=True, owner__isnull=True).first()
    if course is None:
        return _not_found()
    if request.method == "POST":
        StudentCourse.objects.get_or_create(user=request.user, course=course)
        return Response({"course": course.pk, "is_selected": True})
    StudentCourse.objects.filter(user=request.user, course=course).delete()
    return Response({"course": course.pk, "is_selected": False})
