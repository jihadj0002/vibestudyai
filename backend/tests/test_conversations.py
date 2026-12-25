import json
import threading
import time
from decimal import Decimal

import pytest
from django.contrib import admin
from django.contrib.auth.models import AnonymousUser
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.urls import reverse
from rest_framework.test import APIClient

from academic.models import Course, CourseTopic
from accounts.models import User
from ai_engine.gateway import AllProvidersFailed, StreamDelta, StreamDone
from ai_engine.models import AIModel, AIRequest
from ai_engine.providers import Usage
from ai_engine.seeding import seed_gateway
from conversations import generation as generation_module
from conversations.models import (
    Conversation,
    Message,
    MessageRole,
    MessageStatus,
)
from conversations.services import auto_title, deepest_leaf, path_messages, preview_text

pytestmark = pytest.mark.django_db(transaction=True)

CONVERSATIONS_URL = "/api/v1/conversations/"
CHAT_URL = reverse("ai-chat")


@pytest.fixture(autouse=True)
def _clear_cache_and_sync(settings):
    settings.CHAT_GENERATION_BACKGROUND = False
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def client():
    return APIClient()


@pytest.fixture
def user_a():
    return User.objects.create_user(email="alice@test.com", username="alice", password="pass1234")


@pytest.fixture
def user_b():
    return User.objects.create_user(email="bob@test.com", username="bob", password="pass1234")


@pytest.fixture
def seeded():
    return seed_gateway(provider="mock")


def _chat(client, payload):
    return client.post(CHAT_URL, payload, format="json")


def _detail_url(conversation_id):
    return reverse("conversation-detail", kwargs={"pk": conversation_id})


def _wait_until(predicate, timeout=6.0, interval=0.02):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = predicate()
        if value:
            return value
        time.sleep(interval)
    raise AssertionError("condition was not met before timeout")


def _parse_sse_block(block):
    event = "message"
    data_lines = []
    for line in block.splitlines():
        if line.startswith(":"):
            continue
        if line.startswith("event:"):
            event = line[len("event:") :].strip()
        elif line.startswith("data:"):
            data_lines.append(line[len("data:") :].strip())
    if not data_lines:
        return None
    return event, json.loads("\n".join(data_lines))


def _parse_sse_text(text):
    events = []
    for block in text.strip().split("\n\n"):
        if not block.strip():
            continue
        parsed = _parse_sse_block(block)
        if parsed is not None:
            events.append(parsed)
    return events


def _next_sse_event(iterator):
    for raw in iterator:
        text = raw.decode("utf-8") if isinstance(raw, bytes) else str(raw)
        for block in text.split("\n\n"):
            if not block.strip():
                continue
            parsed = _parse_sse_block(block)
            if parsed is not None:
                return parsed
    raise AssertionError("SSE stream ended unexpectedly")


class RecordingGateway:
    """Wraps the real gateway and records the messages sent to each stream."""

    def __init__(self):
        from ai_engine.gateway import Gateway

        self._real = Gateway()
        self.calls = []

    def stream(self, task, messages, **kwargs):
        self.calls.append({"task": task, "messages": list(messages), **kwargs})
        yield from self._real.stream(task, messages, **kwargs)


class GatedGateway:
    """Yields one chunk, blocks until released, then yields a second chunk."""

    def __init__(self, *, finish=True):
        self.release = threading.Event()
        self.calls = []
        self.finish = finish

    def stream(self, task, messages, *, power="auto", user=None, **kwargs):
        self.calls.append({"task": task, "messages": list(messages), "power": power})
        yield StreamDelta("First part. ")
        if not self.release.wait(timeout=10):
            return
        yield StreamDelta("Second part.")
        if self.finish:
            model = AIModel.objects.get(model_id="mock/low")
            yield StreamDone(
                text="First part. Second part.",
                model=model,
                usage=Usage(prompt_tokens=10, completion_tokens=5),
                cost_usd=Decimal("0.001"),
                credits=Decimal("0.143"),
                request=None,
                provider="mock",
                key_index=0,
                power="low",
            )


def _gated_gateway(monkeypatch, gateway):
    monkeypatch.setattr(generation_module, "get_gateway", lambda: gateway)
    return gateway


# ---------------------------------------------------------------------------
# Models, ownership and helpers
# ---------------------------------------------------------------------------


def test_conversation_and_message_ownership_scoping(user_a, user_b):
    conv_a = Conversation.objects.create(owner=user_a, title="Alice chat")
    conv_b = Conversation.objects.create(owner=user_b, title="Bob chat")
    message_a = Message.objects.create(conversation=conv_a, role=MessageRole.USER, content="A")
    Message.objects.create(conversation=conv_b, role=MessageRole.USER, content="B")

    assert list(Conversation.objects.for_user(user_a)) == [conv_a]
    assert list(Message.objects.for_user(user_a)) == [message_a]
    assert list(Conversation.objects.for_user(AnonymousUser())) == []
    assert list(Message.objects.for_user(AnonymousUser())) == []
    assert str(conv_a) == "Alice chat"
    assert str(message_a) == "user: A"


def test_message_model_clean_rejects_cross_conversation_parent_and_cycles(user_a):
    conv1 = Conversation.objects.create(owner=user_a, title="One")
    conv2 = Conversation.objects.create(owner=user_a, title="Two")
    first = Message.objects.create(conversation=conv1, role=MessageRole.USER, content="q1")
    foreign = Message.objects.create(conversation=conv2, role=MessageRole.USER, content="q2")

    bad = Message(conversation=conv1, parent=foreign, role=MessageRole.ASSISTANT, content="x")
    with pytest.raises(ValidationError):
        bad.full_clean()

    second = Message.objects.create(
        conversation=conv1, parent=first, role=MessageRole.ASSISTANT, content="a1"
    )
    second.full_clean()

    self_parent = Message(conversation=conv1, role=MessageRole.USER, content="loop")
    self_parent.save()
    self_parent.parent = self_parent
    with pytest.raises(ValidationError):
        self_parent.full_clean()

    Message.objects.filter(pk=first.pk).update(parent=second)
    first.refresh_from_db()
    with pytest.raises(ValidationError):
        first.full_clean()


def test_service_helpers_for_titles_paths_and_leaves(user_a):
    assert auto_title("  hello \n  world  ") == "hello world"
    long_text = "x" * 100
    assert len(auto_title(long_text)) == 60
    assert auto_title(long_text).endswith("…")
    assert auto_title("") == ""
    assert preview_text("a" * 200).endswith("…")
    assert len(preview_text("a" * 200)) == 120

    conv = Conversation.objects.create(owner=user_a, title="t")
    root = Message.objects.create(conversation=conv, role=MessageRole.USER, content="root")
    answer = Message.objects.create(
        conversation=conv, parent=root, role=MessageRole.ASSISTANT, content="answer"
    )
    follow_up = Message.objects.create(
        conversation=conv, parent=answer, role=MessageRole.USER, content="follow"
    )
    newer = Message.objects.create(
        conversation=conv, parent=answer, role=MessageRole.ASSISTANT, content="newer"
    )
    assert path_messages(follow_up) == [root, answer, follow_up]
    assert path_messages(None) == []
    assert deepest_leaf(answer) == newer
    assert deepest_leaf(follow_up) == follow_up


# ---------------------------------------------------------------------------
# Conversation CRUD
# ---------------------------------------------------------------------------


def test_conversations_require_authentication(client):
    assert client.get(CONVERSATIONS_URL).status_code in (401, 403)
    assert client.post(CONVERSATIONS_URL, {"title": "x"}, format="json").status_code in (401, 403)
    assert _chat(client, {"content": "hi"}).status_code in (401, 403)


def test_conversation_crud_is_owner_scoped(client, user_a, user_b):
    client.force_login(user_a)
    created = client.post(CONVERSATIONS_URL, {"title": "Physics"}, format="json")
    assert created.status_code == 201, created.data
    conv_id = created.data["id"]
    assert created.data["title"] == "Physics"
    assert created.data["power"] == "auto"
    assert created.data["preview"] == ""
    assert created.data["message_count"] == 0
    assert Conversation.objects.get(pk=conv_id).owner == user_a

    listing = client.get(CONVERSATIONS_URL)
    assert listing.status_code == 200
    assert [row["id"] for row in listing.data] == [conv_id]

    patched = client.patch(
        _detail_url(conv_id), {"title": "Renamed", "power": "high"}, format="json"
    )
    assert patched.status_code == 200
    assert patched.data["title"] == "Renamed"
    assert patched.data["power"] == "high"

    empty_detail = client.get(_detail_url(conv_id))
    assert empty_detail.status_code == 200
    assert empty_detail.data["messages"] == []
    assert empty_detail.data["leaf"] is None

    client.force_login(user_b)
    assert client.get(CONVERSATIONS_URL).data == []
    assert client.get(_detail_url(conv_id)).status_code == 404
    assert client.patch(_detail_url(conv_id), {"title": "Hijack"}, format="json").status_code == 404
    assert client.delete(_detail_url(conv_id)).status_code == 404

    client.force_login(user_a)
    assert client.delete(_detail_url(conv_id)).status_code == 204
    assert Conversation.objects.filter(pk=conv_id).exists() is False


def test_conversation_course_and_topic_are_validated(client, user_a, user_b):
    course_a = Course.objects.create(owner=user_a, name="Numerical Methods")
    topic_a = CourseTopic.objects.create(course=course_a, title="Lagrange Interpolation")
    other_topic = CourseTopic.objects.create(course=course_a, title="Newton Interpolation")
    course_b = Course.objects.create(owner=user_b, name="Bob Course")

    client.force_login(user_a)
    ok = client.post(
        CONVERSATIONS_URL,
        {"title": "NM", "course": course_a.id, "topic": topic_a.id},
        format="json",
    )
    assert ok.status_code == 201, ok.data
    assert ok.data["course_name"] == "Numerical Methods"
    assert ok.data["topic_name"] == "Lagrange Interpolation"

    foreign = client.post(CONVERSATIONS_URL, {"title": "X", "course": course_b.id}, format="json")
    assert foreign.status_code == 400
    assert "course" in foreign.data

    other_topic_same_course = client.post(
        CONVERSATIONS_URL,
        {"title": "X", "course": course_a.id, "topic": other_topic.id},
        format="json",
    )
    assert other_topic_same_course.status_code == 201

    course_c = Course.objects.create(owner=user_a, name="Other course")
    mismatch = client.post(
        CONVERSATIONS_URL,
        {"title": "X", "course": course_c.id, "topic": topic_a.id},
        format="json",
    )
    assert mismatch.status_code == 400
    assert "topic" in mismatch.data


# ---------------------------------------------------------------------------
# Chat creation, auto-title and follow-up context
# ---------------------------------------------------------------------------


def test_chat_creates_conversation_auto_titles_and_generates(client, user_a, seeded):
    client.force_login(user_a)
    long_question = (
        "Explain Lagrange interpolation in detail with a worked numerical example and steps"
    )
    resp = _chat(client, {"content": f"  {long_question}  ", "power": "low"})
    assert resp.status_code == 201, resp.data
    data = resp.data
    conv_id = data["conversation"]["id"]
    user_msg = data["user_message"]
    assistant = data["assistant_message"]

    assert data["conversation"]["title"] == auto_title(long_question)
    assert data["conversation"]["title"].endswith("…")
    assert len(data["conversation"]["title"]) == 60
    assert data["conversation"]["message_count"] == 2
    assert data["conversation"]["preview"].startswith("[mock/low] Mock reply:")
    assert user_msg["role"] == "user"
    assert user_msg["content"] == long_question
    assert user_msg["parent"] is None
    assert user_msg["status"] == "complete"
    assert assistant["role"] == "assistant"
    assert assistant["parent"] == user_msg["id"]
    assert assistant["status"] == "complete"
    assert assistant["content"].startswith("[mock/low] Mock reply:")
    assert long_question[:80] in assistant["content"]
    assert assistant["model_id"] == "mock/low"
    assert assistant["provider"] == "mock"
    assert assistant["prompt_tokens"] > 0
    assert assistant["completion_tokens"] > 0
    assert data["stream_url"] == f"/api/v1/ai/stream/{assistant['id']}/"

    conv = Conversation.objects.get(pk=conv_id)
    assert conv.current_leaf_id == assistant["id"]
    assert conv.last_message_at is not None
    ai_req = AIRequest.objects.get()
    assert ai_req.task == "chat"
    assert ai_req.model.model_id == "mock/low"
    assert Message.objects.get(pk=assistant["id"]).ai_request_id == ai_req.id

    detail = client.get(_detail_url(conv_id))
    assert detail.status_code == 200
    assert [m["id"] for m in detail.data["messages"]] == [user_msg["id"], assistant["id"]]
    assert detail.data["leaf"] == assistant["id"]
    assert all(len(m["siblings"]) == 1 for m in detail.data["messages"])
    assert detail.data["messages"][1]["sibling_index"] == 0


def test_chat_followup_sends_branch_context_and_keeps_title(client, user_a, seeded, monkeypatch):
    recording = RecordingGateway()
    monkeypatch.setattr(generation_module, "get_gateway", lambda: recording)

    client.force_login(user_a)
    first = _chat(client, {"content": "First question", "power": "low"})
    assert first.status_code == 201
    conv_id = first.data["conversation"]["id"]
    first_answer = first.data["assistant_message"]["content"]
    assert first.data["conversation"]["title"] == "First question"

    second = _chat(client, {"conversation": conv_id, "content": "Second question", "power": "low"})
    assert second.status_code == 201, second.data
    assert second.data["conversation"]["title"] == "First question"
    assert second.data["user_message"]["parent"] == first.data["assistant_message"]["id"]

    assert len(recording.calls) == 2
    call = recording.calls[1]
    assert call["task"] == "chat"
    assert call["power"] == "low"
    assert [m["role"] for m in call["messages"]] == ["system", "user", "assistant", "user"]
    assert call["messages"][1]["content"] == "First question"
    assert call["messages"][2]["content"] == first_answer
    assert call["messages"][3]["content"] == "Second question"
    assert "VibeStudyAI" in call["messages"][0]["content"]

    detail = client.get(_detail_url(conv_id)).data
    assert len(detail["messages"]) == 4
    assert detail["message_count"] == 4


def test_chat_system_prompt_includes_course_and_topic_context(client, user_a, seeded, monkeypatch):
    recording = RecordingGateway()
    monkeypatch.setattr(generation_module, "get_gateway", lambda: recording)
    course = Course.objects.create(owner=user_a, name="Numerical Methods", code="CSE401")
    topic = CourseTopic.objects.create(course=course, title="Lagrange Interpolation")

    client.force_login(user_a)
    resp = _chat(
        client,
        {
            "content": "Explain this topic",
            "power": "low",
            "course": course.id,
            "topic": topic.id,
            "title": "Course chat",
        },
    )
    assert resp.status_code == 201, resp.data
    system_message = recording.calls[0]["messages"][0]["content"]
    assert "Numerical Methods" in system_message
    assert "Lagrange Interpolation" in system_message


def test_chat_validation_and_foreign_objects_return_errors(client, user_a, user_b, seeded):
    client.force_login(user_a)
    invalid = _chat(client, {"content": "   ", "power": "low"})
    assert invalid.status_code == 400
    assert "content" in invalid.data

    invalid_power = _chat(client, {"content": "Hi", "power": "turbo"})
    assert invalid_power.status_code == 400
    assert "power" in invalid_power.data

    missing_conv = _chat(client, {"regenerate": 1})
    assert missing_conv.status_code == 400

    both = _chat(client, {"conversation": 1, "content": "x", "edit_of": 1, "regenerate": 2})
    assert both.status_code == 400

    parent_combo = _chat(client, {"conversation": 1, "regenerate": 2, "parent": 3})
    assert parent_combo.status_code == 400

    created = _chat(client, {"content": "Mine", "power": "low"})
    conv_id = created.data["conversation"]["id"]
    user_msg_id = created.data["user_message"]["id"]
    assistant_id = created.data["assistant_message"]["id"]

    assert _chat(client, {"conversation": 999999, "content": "x"}).status_code == 404
    assert (
        _chat(client, {"conversation": conv_id, "content": "x", "parent": 999999}).status_code
        == 404
    )
    assert (
        _chat(
            client, {"conversation": conv_id, "content": "x", "edit_of": assistant_id}
        ).status_code
        == 400
    )
    assert _chat(client, {"conversation": conv_id, "regenerate": user_msg_id}).status_code == 400

    client.force_login(user_b)
    assert _chat(client, {"conversation": conv_id, "content": "Steal"}).status_code == 404
    assert (
        _chat(
            client, {"conversation": conv_id, "content": "Steal", "edit_of": user_msg_id}
        ).status_code
        == 404
    )
    assert _chat(client, {"conversation": conv_id, "regenerate": assistant_id}).status_code == 404


# ---------------------------------------------------------------------------
# Branching: regenerate and edit
# ---------------------------------------------------------------------------


def test_regenerate_creates_sibling_branch_and_keeps_old_answer(client, user_a, seeded):
    client.force_login(user_a)
    first = _chat(client, {"content": "Explain integration by parts", "power": "low"})
    conv_id = first.data["conversation"]["id"]
    user_msg = first.data["user_message"]
    old_assistant = first.data["assistant_message"]

    resp = _chat(
        client, {"conversation": conv_id, "regenerate": old_assistant["id"], "power": "low"}
    )
    assert resp.status_code == 201, resp.data
    assert resp.data["user_message"] is None
    new_assistant = resp.data["assistant_message"]
    assert new_assistant["id"] != old_assistant["id"]
    assert new_assistant["parent"] == user_msg["id"]
    assert new_assistant["role"] == "assistant"
    assert new_assistant["status"] == "complete"
    assert new_assistant["sibling_index"] == 1
    assert [s["id"] for s in new_assistant["siblings"]] == [
        old_assistant["id"],
        new_assistant["id"],
    ]

    assert Message.objects.filter(pk=old_assistant["id"]).exists()
    assert Message.objects.get(pk=old_assistant["id"]).content == old_assistant["content"]
    assert Message.objects.filter(conversation_id=conv_id).count() == 3
    assert resp.data["conversation"]["current_leaf"] == new_assistant["id"]

    default_detail = client.get(_detail_url(conv_id)).data
    assert [m["id"] for m in default_detail["messages"]] == [user_msg["id"], new_assistant["id"]]
    assert default_detail["leaf"] == new_assistant["id"]
    assert default_detail["messages"][1]["sibling_index"] == 1

    old_detail = client.get(_detail_url(conv_id), {"leaf": old_assistant["id"]}).data
    assert [m["id"] for m in old_detail["messages"]] == [user_msg["id"], old_assistant["id"]]
    assert old_detail["leaf"] == old_assistant["id"]
    assert old_detail["messages"][1]["sibling_index"] == 0
    assert old_detail["current_leaf"] == old_assistant["id"]

    back = client.get(_detail_url(conv_id), {"leaf": new_assistant["id"]}).data
    assert back["leaf"] == new_assistant["id"]
    assert back["messages"][1]["id"] == new_assistant["id"]


def test_edit_creates_new_branch_and_preserves_original(client, user_a, seeded):
    client.force_login(user_a)
    first = _chat(client, {"content": "Original question", "power": "low"})
    conv_id = first.data["conversation"]["id"]
    orig_user = first.data["user_message"]
    orig_assistant = first.data["assistant_message"]

    edit = _chat(
        client,
        {
            "conversation": conv_id,
            "content": "Edited question",
            "edit_of": orig_user["id"],
            "power": "low",
        },
    )
    assert edit.status_code == 201, edit.data
    edited_user = edit.data["user_message"]
    edited_assistant = edit.data["assistant_message"]
    assert edited_user["id"] != orig_user["id"]
    assert edited_user["parent"] is None
    assert edited_user["content"] == "Edited question"
    assert edited_assistant["parent"] == edited_user["id"]
    assert edited_assistant["status"] == "complete"
    assert edited_user["sibling_index"] == 1
    assert [s["id"] for s in edited_user["siblings"]] == [orig_user["id"], edited_user["id"]]
    assert edit.data["conversation"]["title"] == "Original question"

    assert Message.objects.filter(conversation_id=conv_id).count() == 4
    assert Message.objects.get(pk=orig_assistant["id"]).parent_id == orig_user["id"]

    default_detail = client.get(_detail_url(conv_id)).data
    assert [m["id"] for m in default_detail["messages"]] == [
        edited_user["id"],
        edited_assistant["id"],
    ]
    old_detail = client.get(_detail_url(conv_id), {"leaf": orig_assistant["id"]}).data
    assert [m["id"] for m in old_detail["messages"]] == [orig_user["id"], orig_assistant["id"]]
    assert old_detail["messages"][0]["sibling_index"] == 0

    follow = _chat(
        client,
        {
            "conversation": conv_id,
            "content": "Follow up",
            "parent": edited_assistant["id"],
            "power": "low",
        },
    )
    assert follow.status_code == 201
    follow_user = follow.data["user_message"]
    follow_assistant = follow.data["assistant_message"]
    assert follow_user["parent"] == edited_assistant["id"]

    edit_follow = _chat(
        client,
        {
            "conversation": conv_id,
            "content": "Edited follow up",
            "edit_of": follow_user["id"],
            "power": "low",
        },
    )
    assert edit_follow.status_code == 201, edit_follow.data
    assert edit_follow.data["user_message"]["parent"] == edited_assistant["id"]
    assert (
        edit_follow.data["conversation"]["current_leaf"]
        == edit_follow.data["assistant_message"]["id"]
    )

    path = [m["id"] for m in client.get(_detail_url(conv_id)).data["messages"]]
    assert path == [
        edited_user["id"],
        edited_assistant["id"],
        edit_follow.data["user_message"]["id"],
        edit_follow.data["assistant_message"]["id"],
    ]
    original_branch = client.get(_detail_url(conv_id), {"leaf": follow_assistant["id"]}).data
    assert [m["id"] for m in original_branch["messages"]] == [
        edited_user["id"],
        edited_assistant["id"],
        follow_user["id"],
        follow_assistant["id"],
    ]


def test_regenerate_on_untitled_conversation_auto_titles(client, user_a, seeded):
    conv = Conversation.objects.create(owner=user_a, title="")
    user_msg = Message.objects.create(
        conversation=conv, role=MessageRole.USER, content="Manually stored question"
    )
    assistant = Message.objects.create(
        conversation=conv,
        parent=user_msg,
        role=MessageRole.ASSISTANT,
        content="old answer",
        status=MessageStatus.COMPLETE,
    )
    client.force_login(user_a)
    resp = _chat(client, {"conversation": conv.id, "regenerate": assistant.id, "power": "low"})
    assert resp.status_code == 201, resp.data
    conv.refresh_from_db()
    assert conv.title == "Manually stored question"


def test_conversation_detail_invalid_leaf_returns_400_or_404(client, user_a, user_b, seeded):
    client.force_login(user_a)
    first = _chat(client, {"content": "Question", "power": "low"})
    conv_id = first.data["conversation"]["id"]
    other = _chat(client, {"content": "Other", "power": "low"})
    other_leaf = other.data["assistant_message"]["id"]

    assert client.get(_detail_url(conv_id), {"leaf": "abc"}).status_code == 400
    assert client.get(_detail_url(conv_id), {"leaf": 999999}).status_code == 404
    assert client.get(_detail_url(conv_id), {"leaf": other_leaf}).status_code == 404


# ---------------------------------------------------------------------------
# Streaming, stop and resume
# ---------------------------------------------------------------------------


def test_stream_endpoint_emits_snapshot_and_done_for_completed_message(
    client, user_a, user_b, seeded
):
    client.force_login(user_a)
    created = _chat(client, {"content": "What is a derivative?", "power": "low"})
    assistant = created.data["assistant_message"]
    stream_url = created.data["stream_url"]

    resp = client.get(stream_url)
    assert resp.status_code == 200
    assert resp["Content-Type"].startswith("text/event-stream")
    assert resp["Cache-Control"] == "no-cache"
    body = b"".join(resp.streaming_content).decode("utf-8")
    events = _parse_sse_text(body)
    assert [name for name, _ in events] == ["snapshot", "done"]
    assert events[0][1]["message"]["id"] == assistant["id"]
    assert events[0][1]["message"]["content"] == assistant["content"]
    assert events[1][1]["message"]["status"] == "complete"
    assert events[1][1]["message"]["content"] == assistant["content"]

    client_user_msg_stream = client.get(
        reverse("ai-stream", kwargs={"pk": created.data["user_message"]["id"]})
    )
    assert client_user_msg_stream.status_code == 404

    client.force_login(user_b)
    assert client.get(stream_url).status_code == 404

    client.logout()
    assert client.get(stream_url).status_code in (401, 403)


def test_stream_resumes_after_disconnect_with_partial_snapshot(
    client, user_a, seeded, settings, monkeypatch
):
    settings.CHAT_GENERATION_BACKGROUND = True
    gated = _gated_gateway(monkeypatch, GatedGateway(finish=True))
    client.force_login(user_a)

    created = _chat(client, {"content": "Stream slowly", "power": "low"})
    assert created.status_code == 201, created.data
    assistant_id = created.data["assistant_message"]["id"]
    stream_url = created.data["stream_url"]

    _wait_until(lambda: Message.objects.filter(pk=assistant_id, content="First part. ").exists())
    assert Message.objects.get(pk=assistant_id).status == MessageStatus.STREAMING

    first_stream = client.get(stream_url)
    first_events = iter(first_stream.streaming_content)
    event, data = _next_sse_event(first_events)
    assert event == "snapshot"
    assert data["message"]["content"] == "First part. "
    assert data["message"]["status"] == "streaming"
    first_stream.close()

    second_stream = client.get(stream_url)
    second_events = iter(second_stream.streaming_content)
    event, data = _next_sse_event(second_events)
    assert event == "snapshot"
    assert data["message"]["content"] == "First part. "
    assert data["message"]["status"] == "streaming"

    gated.release.set()

    event, data = _next_sse_event(second_events)
    assert event == "delta"
    assert data["text"] == "Second part."

    event, data = _next_sse_event(second_events)
    assert event == "done"
    assert data["message"]["status"] == "complete"
    assert data["message"]["content"] == "First part. Second part."
    assert data["message"]["prompt_tokens"] == 10
    assert data["message"]["completion_tokens"] == 5
    second_stream.close()


def test_stop_generation_saves_partial_content_and_marks_stopped(
    client, user_a, seeded, settings, monkeypatch
):
    settings.CHAT_GENERATION_BACKGROUND = True
    gated = _gated_gateway(monkeypatch, GatedGateway(finish=False))
    client.force_login(user_a)

    created = _chat(client, {"content": "Long answer please", "power": "low"})
    assert created.status_code == 201, created.data
    assistant_id = created.data["assistant_message"]["id"]

    _wait_until(lambda: Message.objects.filter(pk=assistant_id, content="First part. ").exists())
    stop_url = reverse("ai-message-stop", kwargs={"pk": assistant_id})
    stopped = client.post(stop_url)
    assert stopped.status_code == 200, stopped.data
    assert stopped.data["message"]["id"] == assistant_id
    row = Message.objects.get(pk=assistant_id)
    assert row.cancel_requested is True

    gated.release.set()
    final = _wait_until(
        lambda: Message.objects.filter(pk=assistant_id, status=MessageStatus.STOPPED).first()
    )
    assert final.content == "First part. "
    assert "Second" not in final.content
    assert AIRequest.objects.filter(pk=final.ai_request_id).exists() is False

    detail = client.get(_detail_url(created.data["conversation"]["id"])).data
    assert detail["messages"][-1]["status"] == "stopped"
    assert detail["messages"][-1]["content"] == "First part. "


def test_stop_completed_message_is_a_noop(client, user_a, seeded):
    client.force_login(user_a)
    created = _chat(client, {"content": "Done already", "power": "low"})
    assistant_id = created.data["assistant_message"]["id"]
    resp = client.post(reverse("ai-message-stop", kwargs={"pk": assistant_id}))
    assert resp.status_code == 200
    assert resp.data["message"]["status"] == "complete"
    assert Message.objects.get(pk=assistant_id).cancel_requested is False


def test_gateway_failure_marks_error_and_stream_reports_error(client, user_a, seeded, monkeypatch):
    class FailingGateway:
        def stream(self, task, messages, **kwargs):
            raise AllProvidersFailed(task=task, power="low", errors=["primary: boom"])

    monkeypatch.setattr(generation_module, "get_gateway", lambda: FailingGateway())
    client.force_login(user_a)
    created = _chat(client, {"content": "Will fail", "power": "low"})
    assert created.status_code == 201, created.data
    assistant = created.data["assistant_message"]
    assert assistant["status"] == "error"
    assert "All providers failed" in assistant["error"]
    assert "boom" in assistant["error"]
    assert assistant["content"] == ""

    resp = client.get(created.data["stream_url"])
    body = b"".join(resp.streaming_content).decode("utf-8")
    events = _parse_sse_text(body)
    assert [name for name, _ in events] == ["snapshot", "error"]
    assert events[1][1]["message"]["status"] == "error"
    assert "All providers failed" in events[1][1]["message"]["error"]


def test_stop_endpoint_owner_scoping_and_role_validation(client, user_a, user_b, seeded):
    client.force_login(user_a)
    created = _chat(client, {"content": "Mine", "power": "low"})
    assistant_id = created.data["assistant_message"]["id"]
    user_message_id = created.data["user_message"]["id"]

    assert (
        client.post(reverse("ai-message-stop", kwargs={"pk": user_message_id})).status_code == 404
    )
    assert client.post(reverse("ai-message-stop", kwargs={"pk": 999999})).status_code == 404
    client.force_login(user_b)
    assert client.post(reverse("ai-message-stop", kwargs={"pk": assistant_id})).status_code == 404


def test_conversation_admin_registration():
    assert admin.site.is_registered(Conversation)
    assert admin.site.is_registered(Message)
