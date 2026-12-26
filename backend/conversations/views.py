from __future__ import annotations

import hashlib
import json
import time

from django.conf import settings
from django.core.cache import cache
from django.db.models import Q
from django.http import StreamingHttpResponse
from django.urls import reverse
from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.utils.encoders import JSONEncoder

from ai_engine.gateway import GatewayError, get_gateway
from ai_engine.models import Power, Task
from ai_engine.routing import RoutingError
from billing.models import InsufficientCredits, PlanRestriction
from billing.services import check_power_allowed, estimate_chat_credits, reserve_credits

from .generation import is_running, request_stop, start_generation
from .models import (
    Collection,
    CollectionItem,
    Conversation,
    ConversationFolder,
    Message,
    MessageBookmark,
    MessageFeedback,
    MessageRole,
    MessageStatus,
    Note,
)
from .serializers import (
    BookmarkRequestSerializer,
    BookmarkResponseSerializer,
    ChatRequestSerializer,
    ChatResponseSerializer,
    CollectionDetailSerializer,
    CollectionItemSerializer,
    CollectionSerializer,
    CollectRequestSerializer,
    CollectResponseSerializer,
    ConversationDetailSerializer,
    ConversationFolderSerializer,
    ConversationSerializer,
    GuestChatResponseSerializer,
    GuestChatSerializer,
    MessageNoteRequestSerializer,
    MessageSerializer,
    NoteSerializer,
    RateRequestSerializer,
    RateResponseSerializer,
    ReportRequestSerializer,
    ReportResponseSerializer,
    StopResponseSerializer,
)
from .services import (
    EXPLANATION_STYLE_PROMPTS,
    SYSTEM_PROMPT,
    auto_title,
    build_llm_messages,
    path_messages,
    resolve_leaf,
)

STREAM_POLL_SECONDS = 0.05
STREAM_HEARTBEAT_POLLS = 40


def _not_found():
    return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)


def _bad_request(detail):
    if isinstance(detail, dict):
        return Response(detail, status=status.HTTP_400_BAD_REQUEST)
    return Response({"detail": detail}, status=status.HTTP_400_BAD_REQUEST)


def _billing_error_response(exc):
    if isinstance(exc, PlanRestriction):
        return Response(
            {
                "detail": str(exc),
                "code": "plan_restriction",
                "power": exc.power,
                "max_power": exc.max_power,
                "plan": exc.plan_code,
            },
            status=status.HTTP_403_FORBIDDEN,
        )
    return Response(
        {
            "detail": str(exc),
            "code": "insufficient_credits",
            "required": str(getattr(exc, "required", "")),
            "available": str(getattr(exc, "available", "")),
        },
        status=status.HTTP_402_PAYMENT_REQUIRED,
    )


def _rollback_chat_attempt(
    *,
    conversation,
    assistant,
    user_message,
    created_user_message,
    created_conversation,
    snapshot,
):
    assistant.delete()
    if created_conversation:
        conversation.delete()
        return
    if created_user_message and user_message is not None:
        user_message.delete()
    if snapshot is not None:
        Conversation.objects.filter(pk=conversation.pk).update(**snapshot)


def _sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, cls=JSONEncoder)}\n\n"


def _conversation_for_user(user, pk: int):
    return (
        Conversation.objects.for_user(user)
        .select_related("course", "topic", "folder")
        .filter(pk=pk)
        .first()
    )


def _folder_for_user(user, pk: int):
    return ConversationFolder.objects.filter(pk=pk, owner=user).first()


def _message_for_user(user, pk: int):
    return (
        Message.objects.for_user(user)
        .select_related(
            "conversation",
            "parent",
            "model",
            "conversation__course",
            "conversation__topic",
        )
        .filter(pk=pk)
        .first()
    )


def _resolve_collection(user, data):
    raw_id = data.get("collection")
    if raw_id in (None, ""):
        raw_id = data.get("collection_id")
    if raw_id not in (None, ""):
        try:
            collection_id = int(raw_id)
        except (TypeError, ValueError) as exc:
            raise ValueError("Invalid collection.") from exc
        collection = Collection.objects.filter(pk=collection_id, user=user).first()
        if collection is None:
            raise ValueError("Collection not found.")
        return collection
    name = " ".join(str(data.get("name") or "").split())
    if not name:
        raise ValueError("Provide a collection id or name.")
    if len(name) > 100:
        raise ValueError("Collection name must be at most 100 characters.")
    collection = Collection.objects.filter(user=user, name__iexact=name).first()
    if collection is None:
        collection = Collection.objects.create(user=user, name=name)
    return collection


def _guest_cache_key(request):
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    raw_ip = forwarded.split(",")[0].strip() or request.META.get("REMOTE_ADDR", "unknown")
    digest = hashlib.sha256(raw_ip.encode("utf-8")).hexdigest()[:24]
    return f"guest-chat:{digest}"


def _release_guest_slot(key):
    try:
        cache.decr(key)
    except ValueError:
        pass


# --- Conversations ---


@extend_schema(
    methods=["GET"],
    parameters=[
        OpenApiParameter("q", str, description="Search titles, messages, courses and topics."),
        OpenApiParameter("folder", str, description="Folder id, or 'none' for unfiled."),
        OpenApiParameter("course", int, description="Filter by course id."),
        OpenApiParameter("topic", int, description="Filter by topic id."),
    ],
    responses=ConversationSerializer(many=True),
)
@extend_schema(
    methods=["POST"],
    request=ConversationSerializer,
    responses={201: ConversationSerializer},
)
@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def conversations_view(request):
    if request.method == "POST":
        serializer = ConversationSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        conversation = serializer.save(owner=request.user)
        return Response(
            ConversationSerializer(conversation, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )

    queryset = Conversation.objects.for_user(request.user).select_related(
        "course", "topic", "folder"
    )
    query = (request.query_params.get("q") or request.query_params.get("search") or "").strip()
    if query:
        queryset = queryset.filter(
            Q(title__icontains=query)
            | Q(course__name__icontains=query)
            | Q(course__code__icontains=query)
            | Q(topic__title__icontains=query)
            | Q(messages__content__icontains=query)
        ).distinct()
    raw_folder = request.query_params.get("folder")
    if raw_folder not in (None, ""):
        raw_folder = raw_folder.strip()
        if raw_folder.lower() in {"none", "unfiled", "null"}:
            queryset = queryset.filter(folder__isnull=True)
        else:
            try:
                folder_id = int(raw_folder)
            except (TypeError, ValueError):
                return _bad_request({"folder": ["Invalid folder."]})
            if not ConversationFolder.objects.filter(pk=folder_id, owner=request.user).exists():
                return _bad_request({"folder": ["Invalid folder."]})
            queryset = queryset.filter(folder_id=folder_id)
    for param, field in (("course", "course_id"), ("topic", "topic_id")):
        raw_value = request.query_params.get(param)
        if raw_value in (None, ""):
            continue
        try:
            value = int(raw_value)
        except (TypeError, ValueError):
            return _bad_request({param: [f"Invalid {param}."]})
        queryset = queryset.filter(**{field: value})
    queryset = queryset.order_by("-updated_at", "-id")
    return Response(ConversationSerializer(queryset, many=True, context={"request": request}).data)


@extend_schema(
    methods=["GET"],
    parameters=[
        OpenApiParameter("leaf", int, description="Optional branch leaf message id."),
    ],
    responses={200: ConversationDetailSerializer, 404: OpenApiResponse(description="Not found.")},
)
@extend_schema(
    methods=["PATCH"],
    request=ConversationSerializer,
    responses=ConversationSerializer,
)
@extend_schema(
    methods=["DELETE"],
    responses={204: OpenApiResponse(description="Conversation deleted.")},
)
@api_view(["GET", "PATCH", "DELETE"])
@permission_classes([IsAuthenticated])
def conversation_detail_view(request, pk: int):
    conversation = _conversation_for_user(request.user, pk)
    if conversation is None:
        return _not_found()

    if request.method == "DELETE":
        conversation.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    if request.method == "PATCH":
        serializer = ConversationSerializer(
            conversation, data=request.data, partial=True, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        conversation = serializer.save()
        return Response(ConversationSerializer(conversation, context={"request": request}).data)

    leaf_id = None
    raw_leaf = request.query_params.get("leaf")
    if raw_leaf not in (None, ""):
        try:
            leaf_id = int(raw_leaf)
        except (TypeError, ValueError):
            return _bad_request("Invalid leaf id.")
    try:
        leaf = resolve_leaf(conversation, leaf_id)
    except Message.DoesNotExist:
        return _not_found()

    if leaf_id is not None and leaf is not None and conversation.current_leaf_id != leaf.pk:
        Conversation.objects.filter(pk=conversation.pk).update(current_leaf=leaf)
        conversation.current_leaf = leaf

    context = {
        "request": request,
        "leaf": leaf,
        "path": path_messages(leaf) if leaf is not None else [],
    }
    return Response(ConversationDetailSerializer(conversation, context=context).data)


# --- Chat ---


@extend_schema(
    request=ChatRequestSerializer,
    responses={
        201: ChatResponseSerializer,
        400: OpenApiResponse(description="Validation error."),
        402: OpenApiResponse(description="Insufficient credits."),
        403: OpenApiResponse(description="Requested AI power is not allowed on the plan."),
        404: OpenApiResponse(description="Conversation, parent or target message not found."),
        503: OpenApiResponse(description="No AI route configured for the request."),
    },
)
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def ai_chat_view(request):
    serializer = ChatRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    user = request.user

    conversation = None
    if data.get("conversation") is not None:
        conversation = _conversation_for_user(user, data["conversation"])
        if conversation is None:
            return _not_found()

    requested_power = data.get("power") or (
        conversation.power if conversation is not None else Power.AUTO.value
    )
    try:
        check_power_allowed(user, requested_power)
    except PlanRestriction as exc:
        return _billing_error_response(exc)

    regenerate_id = data.get("regenerate")
    edit_id = data.get("edit_of")
    edit_target = None
    parent_for_assistant = None
    source_text = ""

    if regenerate_id is not None:
        old = (
            Message.objects.filter(
                pk=regenerate_id,
                conversation_id=conversation.pk,
                conversation__owner=user,
            )
            .select_related("parent")
            .first()
        )
        if old is None:
            return _not_found()
        if old.role != MessageRole.ASSISTANT:
            return _bad_request({"regenerate": ["Only assistant messages can be regenerated."]})
        if old.parent is None or old.parent.role != MessageRole.USER:
            return _bad_request({"regenerate": ["This assistant message has no user prompt."]})
        parent_for_assistant = old.parent
        source_text = old.parent.content
    elif edit_id is not None:
        old = (
            Message.objects.filter(
                pk=edit_id,
                conversation_id=conversation.pk,
                conversation__owner=user,
            )
            .select_related("parent")
            .first()
        )
        if old is None:
            return _not_found()
        if old.role != MessageRole.USER:
            return _bad_request({"edit_of": ["Only user messages can be edited."]})
        edit_target = old
        parent_for_assistant = old.parent
        source_text = data["content"]
    else:
        if conversation is None:
            if "parent" in request.data and data.get("parent") is not None:
                return _not_found()
        elif "parent" in request.data:
            parent_id = data.get("parent")
            if parent_id is not None:
                parent_for_assistant = Message.objects.filter(
                    pk=parent_id, conversation_id=conversation.pk
                ).first()
                if parent_for_assistant is None:
                    return _not_found()
        else:
            parent_for_assistant = resolve_leaf(conversation)
        source_text = data["content"]

    created_conversation = conversation is None
    snapshot = None
    if conversation is not None:
        snapshot = {
            "title": conversation.title,
            "power": conversation.power,
            "course_id": conversation.course_id,
            "topic_id": conversation.topic_id,
            "folder_id": conversation.folder_id,
            "explanation_style": conversation.explanation_style,
            "current_leaf_id": conversation.current_leaf_id,
            "last_message_at": conversation.last_message_at,
            "updated_at": conversation.updated_at,
        }

    conv_data = {
        field: data[field]
        for field in ("title", "power", "course", "topic", "folder", "explanation_style")
        if field in data
    }
    if conversation is None:
        conv_serializer = ConversationSerializer(data=conv_data, context={"request": request})
        conv_serializer.is_valid(raise_exception=True)
        conversation = conv_serializer.save(owner=user)
    elif conv_data:
        conv_serializer = ConversationSerializer(
            conversation, data=conv_data, partial=True, context={"request": request}
        )
        conv_serializer.is_valid(raise_exception=True)
        conversation = conv_serializer.save()

    user_message = None
    created_user_message = False
    if regenerate_id is not None:
        pass
    elif edit_target is not None:
        user_message = Message.objects.create(
            conversation=conversation,
            parent=edit_target.parent,
            role=MessageRole.USER,
            content=data["content"],
            status=MessageStatus.COMPLETE,
        )
        created_user_message = True
        parent_for_assistant = user_message
    else:
        user_message = Message.objects.create(
            conversation=conversation,
            parent=parent_for_assistant,
            role=MessageRole.USER,
            content=data["content"],
            status=MessageStatus.COMPLETE,
        )
        created_user_message = True
        parent_for_assistant = user_message

    assistant = Message.objects.create(
        conversation=conversation,
        parent=parent_for_assistant,
        role=MessageRole.ASSISTANT,
        content="",
        status=MessageStatus.PENDING,
    )
    now = timezone.now()
    conversation.current_leaf = assistant
    conversation.last_message_at = now
    if not conversation.title:
        conversation.title = auto_title(source_text)
    conversation.save(update_fields=["current_leaf", "last_message_at", "title", "updated_at"])

    try:
        llm_messages = build_llm_messages(conversation, parent_for_assistant)
        estimate = estimate_chat_credits(llm_messages, power=conversation.power)
        reserve_credits(user, estimate, reference=f"chat:{assistant.pk}")
    except InsufficientCredits as exc:
        _rollback_chat_attempt(
            conversation=conversation,
            assistant=assistant,
            user_message=user_message,
            created_user_message=created_user_message,
            created_conversation=created_conversation,
            snapshot=snapshot,
        )
        return _billing_error_response(exc)
    except RoutingError:
        _rollback_chat_attempt(
            conversation=conversation,
            assistant=assistant,
            user_message=user_message,
            created_user_message=created_user_message,
            created_conversation=created_conversation,
            snapshot=snapshot,
        )
        return Response(
            {"detail": "No AI route configured for this request."},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    start_generation(assistant.pk)
    assistant.refresh_from_db()
    conversation.refresh_from_db()

    payload = {
        "conversation": ConversationSerializer(conversation, context={"request": request}).data,
        "user_message": (
            MessageSerializer(user_message, context={"request": request}).data
            if user_message is not None
            else None
        ),
        "assistant_message": MessageSerializer(assistant, context={"request": request}).data,
        "stream_url": reverse("ai-stream", kwargs={"pk": assistant.pk}),
    }
    return Response(payload, status=status.HTTP_201_CREATED)


def stream_assistant_events(message_id: int):
    message = Message.objects.filter(pk=message_id).first()
    if message is None:
        yield _sse("error", {"detail": "Message not found."})
        return
    last_content = message.content or ""
    yield _sse("snapshot", {"message": MessageSerializer(message).data})

    timeout_seconds = float(getattr(settings, "CHAT_STREAM_TIMEOUT_SECONDS", 300))
    deadline = time.monotonic() + timeout_seconds
    idle_polls = 0
    while message.status in {MessageStatus.PENDING, MessageStatus.STREAMING}:
        if time.monotonic() >= deadline:
            yield _sse(
                "error",
                {
                    "detail": "Stream timed out waiting for generation.",
                    "message": MessageSerializer(message).data,
                },
            )
            return
        time.sleep(STREAM_POLL_SECONDS)
        fresh = Message.objects.filter(pk=message_id).first()
        if fresh is None:
            yield _sse("error", {"detail": "Message no longer exists."})
            return
        message = fresh
        content = message.content or ""
        if content != last_content:
            if content.startswith(last_content):
                delta = content[len(last_content) :]
                last_content = content
                idle_polls = 0
                yield _sse("delta", {"text": delta})
            else:
                last_content = content
                idle_polls = 0
                yield _sse("snapshot", {"message": MessageSerializer(message).data})
        else:
            idle_polls += 1
            if idle_polls % STREAM_HEARTBEAT_POLLS == 0:
                yield ": ping\n\n"

    payload = {"message": MessageSerializer(message).data}
    if message.status == MessageStatus.ERROR:
        yield _sse("error", payload)
    else:
        yield _sse("done", payload)


@extend_schema(
    responses={
        (200, "text/event-stream"): OpenApiResponse(
            response=OpenApiTypes.STR,
            description="Server-sent events: snapshot, delta, done or error.",
        ),
        404: OpenApiResponse(description="Not found."),
    }
)
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def ai_stream_view(request, pk: int):
    message = _message_for_user(request.user, pk)
    if message is None or message.role != MessageRole.ASSISTANT:
        return _not_found()
    if message.status in {MessageStatus.PENDING, MessageStatus.STREAMING} and not is_running(
        message.pk
    ):
        start_generation(message.pk)
    response = StreamingHttpResponse(
        stream_assistant_events(message.pk), content_type="text/event-stream"
    )
    response["Cache-Control"] = "no-cache"
    response["X-Accel-Buffering"] = "no"
    return response


@extend_schema(request=None, responses=StopResponseSerializer)
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def ai_message_stop_view(request, pk: int):
    message = _message_for_user(request.user, pk)
    if message is None or message.role != MessageRole.ASSISTANT:
        return _not_found()
    request_stop(message.pk)
    message.refresh_from_db()
    return Response({"message": MessageSerializer(message).data})


# --- Folders, collections and notes ---


@extend_schema(methods=["GET"], responses=ConversationFolderSerializer(many=True))
@extend_schema(
    methods=["POST"],
    request=ConversationFolderSerializer,
    responses={
        201: ConversationFolderSerializer,
        400: OpenApiResponse(description="Invalid name."),
    },
)
@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def conversation_folders_view(request):
    if request.method == "POST":
        serializer = ConversationFolderSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        folder = serializer.save(owner=request.user)
        return Response(
            ConversationFolderSerializer(folder, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )
    folders = ConversationFolder.objects.filter(owner=request.user).order_by(
        "position", "name", "id"
    )
    return Response(
        ConversationFolderSerializer(folders, many=True, context={"request": request}).data
    )


@extend_schema(methods=["GET"], responses=ConversationFolderSerializer)
@extend_schema(
    methods=["PATCH"],
    request=ConversationFolderSerializer,
    responses=ConversationFolderSerializer,
)
@extend_schema(
    methods=["DELETE"],
    responses={204: OpenApiResponse(description="Folder deleted.")},
)
@api_view(["GET", "PATCH", "DELETE"])
@permission_classes([IsAuthenticated])
def conversation_folder_detail_view(request, pk: int):
    folder = _folder_for_user(request.user, pk)
    if folder is None:
        return _not_found()
    if request.method == "DELETE":
        folder.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    if request.method == "PATCH":
        serializer = ConversationFolderSerializer(
            folder, data=request.data, partial=True, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        folder = serializer.save()
    return Response(ConversationFolderSerializer(folder, context={"request": request}).data)


@extend_schema(methods=["GET"], responses=CollectionSerializer(many=True))
@extend_schema(
    methods=["POST"],
    request=CollectionSerializer,
    responses={201: CollectionSerializer, 400: OpenApiResponse(description="Invalid name.")},
)
@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def collections_view(request):
    if request.method == "POST":
        serializer = CollectionSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        collection = serializer.save(user=request.user)
        return Response(
            CollectionSerializer(collection, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )
    collections = (
        Collection.objects.filter(user=request.user)
        .prefetch_related("items")
        .order_by("-updated_at", "-id")
    )
    return Response(CollectionSerializer(collections, many=True, context={"request": request}).data)


@extend_schema(methods=["GET"], responses=CollectionDetailSerializer)
@extend_schema(
    methods=["PATCH"],
    request=CollectionSerializer,
    responses=CollectionDetailSerializer,
)
@extend_schema(
    methods=["DELETE"],
    responses={204: OpenApiResponse(description="Collection deleted.")},
)
@api_view(["GET", "PATCH", "DELETE"])
@permission_classes([IsAuthenticated])
def collection_detail_view(request, pk: int):
    collection = (
        Collection.objects.filter(pk=pk, user=request.user)
        .prefetch_related("items__message")
        .first()
    )
    if collection is None:
        return _not_found()
    if request.method == "DELETE":
        collection.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    if request.method == "PATCH":
        serializer = CollectionSerializer(
            collection, data=request.data, partial=True, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        collection = serializer.save()
    return Response(CollectionDetailSerializer(collection, context={"request": request}).data)


@extend_schema(responses=NoteSerializer(many=True))
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def notes_view(request):
    notes = Note.objects.filter(user=request.user).select_related("message", "collection")
    return Response(NoteSerializer(notes, many=True, context={"request": request}).data)


@extend_schema(
    methods=["PATCH"],
    request=NoteSerializer,
    responses=NoteSerializer,
)
@extend_schema(
    methods=["DELETE"],
    responses={204: OpenApiResponse(description="Note deleted.")},
)
@api_view(["PATCH", "DELETE"])
@permission_classes([IsAuthenticated])
def note_detail_view(request, pk: int):
    note = Note.objects.filter(pk=pk, user=request.user).first()
    if note is None:
        return _not_found()
    if request.method == "DELETE":
        note.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    serializer = NoteSerializer(note, data=request.data, partial=True)
    serializer.is_valid(raise_exception=True)
    validated = serializer.validated_data
    if "title" in validated:
        title = " ".join((validated["title"] or "").split())
        if not title:
            return _bad_request({"title": ["Note title is required."]})
        if len(title) > 200:
            return _bad_request({"title": ["Note title must be at most 200 characters."]})
        validated["title"] = title
    if "content" in validated:
        content = (validated["content"] or "").strip()
        if not content:
            return _bad_request({"content": ["Note content is required."]})
        validated["content"] = content
    for field, value in validated.items():
        setattr(note, field, value)
    note.save()
    return Response(NoteSerializer(note, context={"request": request}).data)


# --- Message actions ---


@extend_schema(
    methods=["POST"],
    request=BookmarkRequestSerializer,
    responses=BookmarkResponseSerializer,
)
@extend_schema(
    methods=["DELETE"],
    responses=BookmarkResponseSerializer,
)
@api_view(["POST", "DELETE"])
@permission_classes([IsAuthenticated])
def message_bookmark_view(request, pk: int):
    message = _message_for_user(request.user, pk)
    if message is None:
        return _not_found()
    if request.method == "DELETE":
        MessageBookmark.objects.filter(user=request.user, message=message).delete()
        return Response({"bookmarked": False, "message": message.pk})
    if "bookmarked" in request.data:
        desired = bool(request.data.get("bookmarked"))
        if desired:
            MessageBookmark.objects.get_or_create(user=request.user, message=message)
        else:
            MessageBookmark.objects.filter(user=request.user, message=message).delete()
        return Response({"bookmarked": desired, "message": message.pk})
    existing = MessageBookmark.objects.filter(user=request.user, message=message).first()
    if existing is not None:
        existing.delete()
        bookmarked = False
    else:
        MessageBookmark.objects.create(user=request.user, message=message)
        bookmarked = True
    return Response({"bookmarked": bookmarked, "message": message.pk})


@extend_schema(
    request=RateRequestSerializer,
    responses={200: RateResponseSerializer, 400: OpenApiResponse(description="Invalid rating.")},
)
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def message_rate_view(request, pk: int):
    message = _message_for_user(request.user, pk)
    if message is None:
        return _not_found()
    rating = str(request.data.get("rating") or "").strip().lower()
    if rating not in {"", "up", "down"}:
        return _bad_request({"rating": ["Rating must be 'up' or 'down'."]})
    feedback, _ = MessageFeedback.objects.get_or_create(user=request.user, message=message)
    if not rating and feedback.reported_at is None:
        feedback.delete()
    else:
        feedback.rating = rating
        feedback.save(update_fields=["rating", "updated_at"])
    return Response({"rating": rating, "message": message.pk})


@extend_schema(
    request=ReportRequestSerializer,
    responses={
        200: ReportResponseSerializer,
        400: OpenApiResponse(description="Reason is required."),
    },
)
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def message_report_view(request, pk: int):
    message = _message_for_user(request.user, pk)
    if message is None:
        return _not_found()
    reason = " ".join(str(request.data.get("reason") or "").split())
    if not reason:
        return _bad_request({"reason": ["Please provide a reason for the report."]})
    if len(reason) > 2000:
        return _bad_request({"reason": ["Report reason must be at most 2000 characters."]})
    feedback, _ = MessageFeedback.objects.get_or_create(user=request.user, message=message)
    feedback.reported_at = timezone.now()
    feedback.report_reason = reason
    feedback.save(update_fields=["reported_at", "report_reason", "updated_at"])
    return Response(
        {
            "reported": True,
            "message": message.pk,
            "reason": feedback.report_reason,
            "reported_at": feedback.reported_at,
        }
    )


@extend_schema(
    request=MessageNoteRequestSerializer,
    responses={201: NoteSerializer, 400: OpenApiResponse(description="Invalid note data.")},
)
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def message_notes_view(request, pk: int):
    message = _message_for_user(request.user, pk)
    if message is None:
        return _not_found()
    if "content" in request.data:
        content = str(request.data.get("content") or "").strip()
        if not content:
            return _bad_request({"content": ["Note content is required."]})
    else:
        content = (message.content or "").strip()
        if not content:
            return _bad_request({"content": ["This message has no content to save."]})
    title = " ".join(str(request.data.get("title") or "").split())
    if not title:
        title = " ".join((message.conversation.title or "Saved answer").split())[:200]
    if len(title) > 200:
        return _bad_request({"title": ["Note title must be at most 200 characters."]})
    collection = None
    if request.data.get("collection") not in (None, "") or request.data.get(
        "collection_id"
    ) not in (None, ""):
        try:
            collection = _resolve_collection(request.user, request.data)
        except ValueError as exc:
            return _bad_request({"collection": [str(exc)]})
    note = Note.objects.create(
        user=request.user,
        message=message,
        collection=collection,
        title=title,
        content=content,
    )
    return Response(
        NoteSerializer(note, context={"request": request}).data,
        status=status.HTTP_201_CREATED,
    )


@extend_schema(
    request=CollectRequestSerializer,
    responses={
        201: CollectResponseSerializer,
        200: CollectResponseSerializer,
        400: OpenApiResponse(description="Invalid collection."),
    },
)
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def message_collect_view(request, pk: int):
    message = _message_for_user(request.user, pk)
    if message is None:
        return _not_found()
    try:
        collection = _resolve_collection(request.user, request.data)
    except ValueError as exc:
        return _bad_request({"collection": [str(exc)]})
    item, created = CollectionItem.objects.get_or_create(collection=collection, message=message)
    return Response(
        {
            "created": created,
            "item": CollectionItemSerializer(item, context={"request": request}).data,
            "collection": CollectionSerializer(collection, context={"request": request}).data,
        },
        status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
    )


# --- Guest chat ---


@extend_schema(
    request=GuestChatSerializer,
    responses={
        200: GuestChatResponseSerializer,
        400: OpenApiResponse(description="Validation error."),
        429: OpenApiResponse(description="Guest allowance reached."),
        503: OpenApiResponse(description="AI service unavailable."),
    },
    auth=[],
)
@api_view(["POST"])
@permission_classes([AllowAny])
def guest_chat_view(request):
    serializer = GuestChatSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    limit = max(0, int(getattr(settings, "GUEST_CHAT_LIMIT", 3)))
    if limit == 0:
        return Response(
            {
                "detail": "Guest access is currently unavailable.",
                "code": "guest_limit_reached",
                "limit": 0,
                "remaining": 0,
            },
            status=status.HTTP_429_TOO_MANY_REQUESTS,
        )
    key = _guest_cache_key(request)
    cache.add(key, 0, timeout=86400)
    try:
        used = cache.incr(key)
    except ValueError:
        cache.set(key, 1, timeout=86400)
        used = 1
    if used > limit:
        _release_guest_slot(key)
        return Response(
            {
                "detail": "Guest allowance reached. Create a free account to continue.",
                "code": "guest_limit_reached",
                "limit": limit,
                "remaining": 0,
            },
            status=status.HTTP_429_TOO_MANY_REQUESTS,
        )
    system_prompt = SYSTEM_PROMPT
    style = (data.get("explanation_style") or "").strip()
    if style in EXPLANATION_STYLE_PROMPTS:
        system_prompt += " Explanation style: " + EXPLANATION_STYLE_PROMPTS[style]
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": data["content"]},
    ]
    try:
        result = get_gateway().complete(Task.CHAT, messages, power=Power.LOW, user=None)
    except (GatewayError, RoutingError):
        _release_guest_slot(key)
        return Response(
            {
                "detail": "The AI tutor is temporarily unavailable. Please try again.",
                "code": "ai_unavailable",
            },
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    return Response(
        {
            "reply": result.text,
            "provider": result.provider,
            "model": result.model.model_id,
            "power": result.power,
            "credits": str(result.credits),
            "limit": limit,
            "remaining": max(limit - used, 0),
        }
    )
