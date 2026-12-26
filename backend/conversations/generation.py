"""Background chat generation: stream from the AI gateway into a Message row."""

from __future__ import annotations

import logging
import threading
import time

from django.conf import settings
from django.db import close_old_connections
from django.utils import timezone

from ai_engine.gateway import AllProvidersFailed, StreamDelta, StreamDone, get_gateway
from ai_engine.models import Task
from billing import services as billing_services
from billing.models import ReservationStatus

from .models import Conversation, Message, MessageRole, MessageStatus
from .services import build_llm_messages

CANCEL_POLL_SECONDS = 0.4

logger = logging.getLogger(__name__)
_lock = threading.Lock()
_stop_events: dict[int, threading.Event] = {}
_running: set[int] = set()


def is_running(message_id: int) -> bool:
    with _lock:
        return message_id in _running


def request_stop(message_id: int) -> bool:
    """Ask a pending/streaming assistant message to stop. Returns True if active."""
    updated = Message.objects.filter(
        pk=message_id,
        status__in=[MessageStatus.PENDING, MessageStatus.STREAMING],
        role=MessageRole.ASSISTANT,
    ).update(cancel_requested=True, updated_at=timezone.now())
    with _lock:
        event = _stop_events.get(message_id)
    if event is not None:
        event.set()
    return bool(updated)


def _cleanup(message_id: int) -> None:
    with _lock:
        _running.discard(message_id)
        _stop_events.pop(message_id, None)


def _release_chat_reservation(reservation) -> None:
    if reservation is None:
        return
    try:
        billing_services.release_reservation(reservation)
    except Exception:
        logger.exception("Failed to release billing reservation %s", reservation.pk)


def _release_for_message(message_id: int) -> None:
    try:
        reservation = billing_services.reservation_for_message(message_id)
        if reservation is not None and reservation.status == ReservationStatus.RESERVED:
            _release_chat_reservation(reservation)
    except Exception:
        logger.exception("Failed to look up billing reservation for message %s", message_id)


def _thread_target(message_id: int, stop_event: threading.Event) -> None:
    try:
        close_old_connections()
        run_generation(message_id, stop_event)
    except Exception as exc:  # keep the row from hanging in pending/streaming forever
        Message.objects.filter(
            pk=message_id,
            status__in=[MessageStatus.PENDING, MessageStatus.STREAMING],
        ).update(
            status=MessageStatus.ERROR,
            error=f"generation worker failed: {type(exc).__name__}: {exc}"[:2000],
            updated_at=timezone.now(),
        )
        _release_for_message(message_id)
    finally:
        _cleanup(message_id)
        close_old_connections()


def start_generation(message_id: int, *, background: bool | None = None):
    """Start (or run synchronously) generation for an assistant placeholder."""
    if background is None:
        background = bool(getattr(settings, "CHAT_GENERATION_BACKGROUND", True))
    with _lock:
        if message_id in _running:
            return None
        _running.add(message_id)
        stop_event = threading.Event()
        _stop_events[message_id] = stop_event
    if not background:
        try:
            run_generation(message_id, stop_event)
        finally:
            _cleanup(message_id)
        return None
    thread = threading.Thread(
        target=_thread_target,
        args=(message_id, stop_event),
        daemon=True,
        name=f"chat-generation-{message_id}",
    )
    thread.start()
    return thread


def _save_progress(message: Message, *, status: str | None = None) -> None:
    fields = ["content", "updated_at"]
    if status is not None:
        message.status = status
        fields.append("status")
    if message.error:
        fields.append("error")
    message.save(update_fields=fields)


def run_generation(message_id: int, stop_event: threading.Event) -> None:
    message = (
        Message.objects.select_related(
            "conversation",
            "conversation__owner",
            "conversation__course",
            "conversation__topic",
            "parent",
        )
        .filter(pk=message_id)
        .first()
    )
    if message is None or message.role != MessageRole.ASSISTANT:
        return
    if message.status not in {MessageStatus.PENDING, MessageStatus.STREAMING}:
        _release_for_message(message_id)
        return
    reservation = billing_services.reservation_for_message(message.pk)
    conversation = message.conversation

    message.content = ""
    message.error = ""
    _save_progress(message, status=MessageStatus.STREAMING)

    done: StreamDone | None = None
    cancelled = False
    last_cancel_check = time.monotonic()

    try:
        llm_messages = build_llm_messages(conversation, message.parent)
        gateway = get_gateway()
        for event in gateway.stream(
            Task.CHAT,
            llm_messages,
            power=conversation.power,
            user=conversation.owner,
        ):
            now = time.monotonic()
            if stop_event.is_set():
                cancelled = True
                break
            if now - last_cancel_check >= CANCEL_POLL_SECONDS:
                last_cancel_check = now
                if Message.objects.filter(pk=message.pk, cancel_requested=True).exists():
                    cancelled = True
                    break
            if isinstance(event, StreamDelta):
                if event.text:
                    message.content += event.text
                    _save_progress(message)
            elif isinstance(event, StreamDone):
                done = event

        if cancelled:
            _save_progress(message, status=MessageStatus.STOPPED)
            _release_chat_reservation(reservation)
            return
        if done is None:
            raise RuntimeError("AI gateway stream ended without a final event.")

        message.content = done.text
        message.status = MessageStatus.COMPLETE
        message.model = done.model
        message.provider = done.provider
        message.prompt_tokens = done.usage.prompt_tokens
        message.completion_tokens = done.usage.completion_tokens
        message.cost_usd = done.cost_usd
        message.credits = done.credits
        message.ai_request = done.request
        message.error = ""
        message.save(
            update_fields=[
                "content",
                "status",
                "model",
                "provider",
                "prompt_tokens",
                "completion_tokens",
                "cost_usd",
                "credits",
                "ai_request",
                "error",
                "updated_at",
            ]
        )
        now = timezone.now()
        Conversation.objects.filter(pk=conversation.pk).update(
            updated_at=now,
            last_message_at=now,
        )
        if reservation is not None:
            try:
                done_model = getattr(done, "model", None)
                billing_services.record_chat_usage(
                    reservation,
                    provider=done.provider,
                    model_id=getattr(done_model, "model_id", ""),
                    usage=done.usage,
                    cost_usd=done.cost_usd,
                    credits=done.credits,
                    message=message,
                    ai_request=done.request,
                )
            except Exception:
                logger.exception("Failed to settle billing for message %s", message.pk)
                _release_chat_reservation(reservation)
    except AllProvidersFailed as exc:
        message.error = str(exc)[:2000]
        _save_progress(message, status=MessageStatus.ERROR)
        _release_chat_reservation(reservation)
    except Exception as exc:
        message.error = f"{type(exc).__name__}: {exc}"[:2000]
        _save_progress(message, status=MessageStatus.ERROR)
        _release_chat_reservation(reservation)
