from __future__ import annotations

import json
import time

from django.conf import settings
from django.http import StreamingHttpResponse
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.utils.encoders import JSONEncoder

from .generation import is_running, request_stop, start_generation
from .models import Conversation, Message, MessageRole, MessageStatus
from .serializers import (
    ChatRequestSerializer,
    ConversationDetailSerializer,
    ConversationSerializer,
    MessageSerializer,
)
from .services import auto_title, path_messages, resolve_leaf

STREAM_POLL_SECONDS = 0.05
STREAM_HEARTBEAT_POLLS = 40


def _not_found():
    return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)


def _bad_request(detail):
    if isinstance(detail, dict):
        return Response(detail, status=status.HTTP_400_BAD_REQUEST)
    return Response({"detail": detail}, status=status.HTTP_400_BAD_REQUEST)


def _sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, cls=JSONEncoder)}\n\n"


def _conversation_for_user(user, pk: int):
    return (
        Conversation.objects.for_user(user).select_related("course", "topic").filter(pk=pk).first()
    )


def _message_for_user(user, pk: int):
    return (
        Message.objects.for_user(user)
        .select_related(
            "conversation", "parent", "model", "conversation__course", "conversation__topic"
        )
        .filter(pk=pk)
        .first()
    )


# --- Conversations ---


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

    queryset = (
        Conversation.objects.for_user(request.user)
        .select_related("course", "topic")
        .order_by("-updated_at", "-id")
    )
    return Response(ConversationSerializer(queryset, many=True, context={"request": request}).data)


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

    conv_data = {
        field: data[field] for field in ("title", "power", "course", "topic") if field in data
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
    regenerate_id = data.get("regenerate")
    edit_id = data.get("edit_of")

    if regenerate_id is not None:
        old = (
            Message.objects.filter(
                pk=regenerate_id, conversation_id=conversation.pk, conversation__owner=user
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
        old = Message.objects.filter(
            pk=edit_id, conversation_id=conversation.pk, conversation__owner=user
        ).first()
        if old is None:
            return _not_found()
        if old.role != MessageRole.USER:
            return _bad_request({"edit_of": ["Only user messages can be edited."]})
        user_message = Message.objects.create(
            conversation=conversation,
            parent=old.parent,
            role=MessageRole.USER,
            content=data["content"],
            status=MessageStatus.COMPLETE,
        )
        parent_for_assistant = user_message
        source_text = data["content"]
    else:
        content = data["content"]
        if "parent" in request.data:
            parent_id = data.get("parent")
            if parent_id is None:
                parent_message = None
            else:
                parent_message = Message.objects.filter(
                    pk=parent_id, conversation_id=conversation.pk
                ).first()
                if parent_message is None:
                    return _not_found()
        else:
            parent_message = resolve_leaf(conversation)
        user_message = Message.objects.create(
            conversation=conversation,
            parent=parent_message,
            role=MessageRole.USER,
            content=content,
            status=MessageStatus.COMPLETE,
        )
        parent_for_assistant = user_message
        source_text = content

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


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def ai_message_stop_view(request, pk: int):
    message = _message_for_user(request.user, pk)
    if message is None or message.role != MessageRole.ASSISTANT:
        return _not_found()
    request_stop(message.pk)
    message.refresh_from_db()
    return Response({"message": MessageSerializer(message).data})
