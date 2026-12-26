from decimal import Decimal

import pytest
from django.core.cache import cache
from django.urls import reverse
from rest_framework.test import APIClient

from academic.models import Course, CourseTopic
from accounts.models import StudentProfile, User
from ai_engine.gateway import AllProvidersFailed, Gateway
from ai_engine.models import AIRequest
from ai_engine.seeding import seed_gateway
from conversations import generation as generation_module
from conversations import views as conversation_views
from conversations.models import (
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

pytestmark = pytest.mark.django_db(transaction=True)

CONVERSATIONS_URL = "/api/v1/conversations/"
CHAT_URL = reverse("ai-chat")
GUEST_URL = reverse("ai-guest-chat")


@pytest.fixture(autouse=True)
def _sync_generation_and_cache(settings):
    settings.CHAT_GENERATION_BACKGROUND = False
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def client():
    return APIClient()


@pytest.fixture
def user_a():
    return User.objects.create_user(email="day7-a@test.com", username="day7a", password="pass1234")


@pytest.fixture
def user_b():
    return User.objects.create_user(email="day7-b@test.com", username="day7b", password="pass1234")


@pytest.fixture
def seeded():
    return seed_gateway(provider="mock")


class RecordingGateway:
    def __init__(self):
        self._real = Gateway()
        self.calls = []

    def stream(self, task, messages, **kwargs):
        self.calls.append({"task": task, "messages": list(messages), **kwargs})
        yield from self._real.stream(task, messages, **kwargs)

    def complete(self, task, messages, **kwargs):
        self.calls.append({"task": task, "messages": list(messages), **kwargs})
        return self._real.complete(task, messages, **kwargs)


def _chat(client, payload):
    return client.post(CHAT_URL, payload, format="json")


def _message(client, message_id):
    return client.get(f"{CONVERSATIONS_URL}{message_id}/")


def _folder_url(folder_id):
    return reverse("conversation-folder-detail", kwargs={"pk": folder_id})


def _collection_url(collection_id):
    return reverse("collection-detail", kwargs={"pk": collection_id})


def _message_action(message_id, action):
    return f"{CONVERSATIONS_URL}messages/{message_id}/{action}/"


def _make_message(user, *, content="Assistant answer", role=MessageRole.ASSISTANT):
    conversation = Conversation.objects.create(owner=user, title="Actions conversation")
    message = Message.objects.create(
        conversation=conversation,
        role=role,
        content=content,
        status=MessageStatus.COMPLETE,
    )
    return conversation, message


# ---------------------------------------------------------------------------
# Explanation style and Week 1 bug fixes
# ---------------------------------------------------------------------------


def test_explanation_style_is_stored_and_sent_to_gateway(client, user_a, seeded, monkeypatch):
    recording = RecordingGateway()
    monkeypatch.setattr(generation_module, "get_gateway", lambda: recording)
    client.force_login(user_a)

    created = _chat(
        client,
        {
            "content": "Derive the quadratic formula",
            "power": "low",
            "explanation_style": "derivation",
        },
    )
    assert created.status_code == 201, created.data
    conversation_id = created.data["conversation"]["id"]
    assert created.data["conversation"]["explanation_style"] == "derivation"
    system = recording.calls[0]["messages"][0]["content"]
    assert "Explanation style:" in system
    assert "Derive every mathematical result step by step" in system

    follow = _chat(
        client,
        {
            "conversation": conversation_id,
            "content": "Now explain for revision",
            "power": "low",
            "explanation_style": "revision_notes",
        },
    )
    assert follow.status_code == 201, follow.data
    assert follow.data["conversation"]["explanation_style"] == "revision_notes"
    system = recording.calls[1]["messages"][0]["content"]
    assert "concise revision notes" in system

    invalid = client.patch(
        f"{CONVERSATIONS_URL}{conversation_id}/",
        {"explanation_style": "loud"},
        format="json",
    )
    assert invalid.status_code == 400
    assert "explanation_style" in invalid.data


def test_explanation_style_falls_back_to_profile_preference(client, user_a, seeded, monkeypatch):
    StudentProfile.objects.create(user=user_a, preferred_explanation_style="analogies")
    recording = RecordingGateway()
    monkeypatch.setattr(generation_module, "get_gateway", lambda: recording)
    client.force_login(user_a)
    response = _chat(client, {"content": "Explain entropy", "power": "low"})
    assert response.status_code == 201, response.data
    system = recording.calls[0]["messages"][0]["content"]
    assert "concrete examples and analogies" in system


def test_invalid_parent_on_new_chat_does_not_create_conversation(client, user_a, seeded):
    client.force_login(user_a)
    response = _chat(client, {"content": "Hello", "power": "low", "parent": 999999})
    assert response.status_code == 404
    assert Conversation.objects.filter(owner=user_a).count() == 0
    assert Message.objects.filter(conversation__owner=user_a).count() == 0


def test_invalid_regenerate_does_not_mutate_conversation_metadata(client, user_a, seeded):
    conv = Conversation.objects.create(
        owner=user_a, title="Original", power="low", explanation_style="simple"
    )
    client.force_login(user_a)
    response = _chat(
        client,
        {
            "conversation": conv.id,
            "regenerate": 999999,
            "title": "Mutated",
            "explanation_style": "exam",
            "power": "medium",
        },
    )
    assert response.status_code == 404
    conv.refresh_from_db()
    assert conv.title == "Original"
    assert conv.power == "low"
    assert conv.explanation_style == "simple"


# ---------------------------------------------------------------------------
# Folders and search
# ---------------------------------------------------------------------------


def test_folder_crud_duplicates_and_ownership(client, user_a, user_b):
    client.force_login(user_a)
    created = client.post(
        CONVERSATIONS_URL + "folders/",
        {"name": "  Calculus  ", "color": "blue"},
        format="json",
    )
    assert created.status_code == 201, created.data
    folder_id = created.data["id"]
    assert created.data["name"] == "Calculus"
    assert created.data["position"] == 0
    assert created.data["conversation_count"] == 0

    second = client.post(CONVERSATIONS_URL + "folders/", {"name": "Physics"}, format="json")
    assert second.status_code == 201, second.data
    assert second.data["position"] == 10

    duplicate = client.post(CONVERSATIONS_URL + "folders/", {"name": "calculus"}, format="json")
    assert duplicate.status_code == 400
    empty = client.post(CONVERSATIONS_URL + "folders/", {"name": "   "}, format="json")
    assert empty.status_code == 400

    Conversation.objects.create(owner=user_a, title="Integrals", folder_id=folder_id)
    listing = client.get(CONVERSATIONS_URL + "folders/")
    assert listing.status_code == 200
    assert [(f["name"], f["conversation_count"]) for f in listing.data] == [
        ("Calculus", 1),
        ("Physics", 0),
    ]

    renamed = client.patch(
        _folder_url(folder_id), {"name": "Analysis", "color": "green"}, format="json"
    )
    assert renamed.status_code == 200
    assert renamed.data["name"] == "Analysis"
    assert renamed.data["color"] == "green"

    client.force_login(user_b)
    assert client.get(_folder_url(folder_id)).status_code == 404
    assert (
        client.patch(_folder_url(folder_id), {"name": "Stolen"}, format="json").status_code == 404
    )
    assert client.delete(_folder_url(folder_id)).status_code == 404

    user_b_folder = client.post(CONVERSATIONS_URL + "folders/", {"name": "Calculus"}, format="json")
    assert user_b_folder.status_code == 201

    client.force_login(user_a)
    deleted = client.delete(_folder_url(folder_id))
    assert deleted.status_code == 204
    conversation = Conversation.objects.get(title="Integrals")
    assert conversation.folder_id is None


def test_conversation_folder_assignment_validates_owner(client, user_a, user_b):
    folder_a = ConversationFolder.objects.create(owner=user_a, name="Mine")
    folder_b = ConversationFolder.objects.create(owner=user_b, name="Theirs")
    conversation = Conversation.objects.create(owner=user_a, title="Chat")

    client.force_login(user_a)
    updated = client.patch(
        f"{CONVERSATIONS_URL}{conversation.id}/",
        {"folder": folder_a.id, "explanation_style": "exam"},
        format="json",
    )
    assert updated.status_code == 200, updated.data
    assert updated.data["folder"] == folder_a.id
    assert updated.data["folder_name"] == "Mine"
    assert updated.data["explanation_style"] == "exam"

    foreign = client.patch(
        f"{CONVERSATIONS_URL}{conversation.id}/",
        {"folder": folder_b.id},
        format="json",
    )
    assert foreign.status_code == 400
    conversation.refresh_from_db()
    assert conversation.folder_id == folder_a.id

    cleared = client.patch(
        f"{CONVERSATIONS_URL}{conversation.id}/",
        {"folder": None},
        format="json",
    )
    assert cleared.status_code == 200
    assert cleared.data["folder"] is None


def test_conversation_search_and_filters_are_scoped(client, user_a, user_b):
    course = Course.objects.create(owner=user_a, name="Numerical Methods", code="MTH401")
    topic = CourseTopic.objects.create(course=course, title="Lagrange Interpolation")
    other_course = Course.objects.create(owner=user_b, name="Secret Course", code="SEC1")
    folder = ConversationFolder.objects.create(owner=user_a, name="Exam prep")

    conv_folder = Conversation.objects.create(
        owner=user_a,
        title="Interpolation notes",
        course=course,
        topic=topic,
        folder=folder,
    )
    Message.objects.create(
        conversation=conv_folder, role=MessageRole.USER, content="Explain Lagrange polynomial"
    )
    conv_unfiled = Conversation.objects.create(owner=user_a, title="Physics revision")
    Message.objects.create(
        conversation=conv_unfiled, role=MessageRole.USER, content="Explain quantum tunnelling"
    )
    conv_foreign = Conversation.objects.create(
        owner=user_b, title="Interpolation secret", course=other_course
    )
    Message.objects.create(
        conversation=conv_foreign, role=MessageRole.USER, content="Explain Lagrange polynomial"
    )

    client.force_login(user_a)
    all_ids = {row["id"] for row in client.get(CONVERSATIONS_URL).data}
    assert all_ids == {conv_folder.id, conv_unfiled.id}
    assert conv_foreign.id not in all_ids

    by_message = client.get(CONVERSATIONS_URL, {"q": "lagrange polynomial"}).data
    assert [row["id"] for row in by_message] == [conv_folder.id]

    by_title = client.get(CONVERSATIONS_URL, {"q": "Physics"}).data
    assert [row["id"] for row in by_title] == [conv_unfiled.id]

    by_course = client.get(CONVERSATIONS_URL, {"q": "Numerical"}).data
    assert [row["id"] for row in by_course] == [conv_folder.id]

    by_topic = client.get(CONVERSATIONS_URL, {"q": "Interpolation"}).data
    assert [row["id"] for row in by_topic] == [conv_folder.id]

    in_folder = client.get(CONVERSATIONS_URL, {"folder": folder.id}).data
    assert [row["id"] for row in in_folder] == [conv_folder.id]

    unfiled = client.get(CONVERSATIONS_URL, {"folder": "none"}).data
    assert [row["id"] for row in unfiled] == [conv_unfiled.id]

    by_course_filter = client.get(CONVERSATIONS_URL, {"course": course.id}).data
    assert [row["id"] for row in by_course_filter] == [conv_folder.id]

    by_topic_filter = client.get(CONVERSATIONS_URL, {"topic": topic.id}).data
    assert [row["id"] for row in by_topic_filter] == [conv_folder.id]

    assert client.get(CONVERSATIONS_URL, {"folder": "abc"}).status_code == 400
    assert client.get(CONVERSATIONS_URL, {"course": "abc"}).status_code == 400
    foreign_folder = ConversationFolder.objects.create(owner=user_b, name="Private")
    assert client.get(CONVERSATIONS_URL, {"folder": foreign_folder.id}).status_code == 400


# ---------------------------------------------------------------------------
# Message actions, notes and collections
# ---------------------------------------------------------------------------


def test_bookmark_rate_and_report_actions(client, user_a, user_b):
    conversation, message = _make_message(user_a)
    client.force_login(user_a)

    toggled = client.post(_message_action(message.id, "bookmark"))
    assert toggled.status_code == 200
    assert toggled.data["bookmarked"] is True
    assert MessageBookmark.objects.filter(user=user_a, message=message).count() == 1

    detail = client.get(f"{CONVERSATIONS_URL}{conversation.id}/").data
    assert detail["messages"][0]["bookmarked"] is True
    assert detail["messages"][0]["rating"] == ""
    assert detail["messages"][0]["reported"] is False

    toggled_off = client.post(_message_action(message.id, "bookmark"))
    assert toggled_off.data["bookmarked"] is False
    assert MessageBookmark.objects.count() == 0

    explicit_on = client.post(
        _message_action(message.id, "bookmark"), {"bookmarked": True}, format="json"
    )
    assert explicit_on.data["bookmarked"] is True
    explicit_off = client.post(
        _message_action(message.id, "bookmark"), {"bookmarked": False}, format="json"
    )
    assert explicit_off.data["bookmarked"] is False

    up = client.post(_message_action(message.id, "rate"), {"rating": "up"}, format="json")
    assert up.status_code == 200
    assert up.data["rating"] == "up"
    assert (
        client.get(f"{CONVERSATIONS_URL}{conversation.id}/").data["messages"][0]["rating"] == "up"
    )

    down = client.post(_message_action(message.id, "rate"), {"rating": "DOWN"}, format="json")
    assert down.status_code == 200
    assert down.data["rating"] == "down"

    invalid = client.post(_message_action(message.id, "rate"), {"rating": "meh"}, format="json")
    assert invalid.status_code == 400

    cleared = client.post(_message_action(message.id, "rate"), {"rating": ""}, format="json")
    assert cleared.status_code == 200
    assert cleared.data["rating"] == ""
    assert not MessageFeedback.objects.filter(user=user_a, message=message).exists()

    missing_reason = client.post(
        _message_action(message.id, "report"), {"reason": "  "}, format="json"
    )
    assert missing_reason.status_code == 400
    too_long = client.post(
        _message_action(message.id, "report"), {"reason": "x" * 2001}, format="json"
    )
    assert too_long.status_code == 400
    reported = client.post(
        _message_action(message.id, "report"), {"reason": "Incorrect derivation"}, format="json"
    )
    assert reported.status_code == 200
    assert reported.data["reported"] is True
    assert reported.data["reason"] == "Incorrect derivation"
    feedback = MessageFeedback.objects.get(user=user_a, message=message)
    assert feedback.reported_at is not None
    assert (
        client.get(f"{CONVERSATIONS_URL}{conversation.id}/").data["messages"][0]["reported"] is True
    )

    assert client.post(_message_action(999999, "bookmark")).status_code == 404
    client.force_login(user_b)
    assert client.post(_message_action(message.id, "bookmark")).status_code == 404
    assert client.post(_message_action(message.id, "rate"), {"rating": "up"}).status_code == 404
    assert client.post(_message_action(message.id, "report"), {"reason": "bad"}).status_code == 404
    assert client.delete(_message_action(message.id, "bookmark")).status_code == 404


def test_save_note_list_patch_delete_and_ownership(client, user_a, user_b):
    _conversation, message = _make_message(user_a, content="A long AI answer about limits.")
    client.force_login(user_a)

    saved = client.post(_message_action(message.id, "notes"))
    assert saved.status_code == 201, saved.data
    note_id = saved.data["id"]
    assert saved.data["content"] == "A long AI answer about limits."
    assert saved.data["title"] == "Actions conversation"
    assert saved.data["message"] == message.id
    assert Note.objects.get(pk=note_id).user == user_a

    custom = client.post(
        _message_action(message.id, "notes"),
        {"title": "Key idea", "content": "Limits describe approaching values."},
        format="json",
    )
    assert custom.status_code == 201
    assert custom.data["title"] == "Key idea"

    empty = client.post(_message_action(message.id, "notes"), {"content": " "}, format="json")
    assert empty.status_code == 400

    listing = client.get(CONVERSATIONS_URL + "notes/")
    assert listing.status_code == 200
    assert {row["title"] for row in listing.data} == {"Actions conversation", "Key idea"}

    patched = client.patch(
        f"{CONVERSATIONS_URL}notes/{note_id}/",
        {"title": "Updated note", "content": "Updated body"},
        format="json",
    )
    assert patched.status_code == 200
    assert patched.data["title"] == "Updated note"
    assert patched.data["content"] == "Updated body"
    assert (
        client.patch(
            f"{CONVERSATIONS_URL}notes/{note_id}/", {"content": ""}, format="json"
        ).status_code
        == 400
    )

    client.force_login(user_b)
    assert client.post(_message_action(message.id, "notes")).status_code == 404
    assert client.get(CONVERSATIONS_URL + "notes/").data == []
    assert (
        client.patch(f"{CONVERSATIONS_URL}notes/{note_id}/", {"title": "Mine"}).status_code == 404
    )
    assert client.delete(f"{CONVERSATIONS_URL}notes/{note_id}/").status_code == 404

    client.force_login(user_a)
    assert client.delete(f"{CONVERSATIONS_URL}notes/{note_id}/").status_code == 204
    assert not Note.objects.filter(pk=note_id).exists()


def test_collections_and_add_answer_actions(client, user_a, user_b):
    conversation, message = _make_message(user_a, content="A detailed proof of Pythagoras.")
    client.force_login(user_a)

    created = client.post(
        CONVERSATIONS_URL + "collections/",
        {"name": "  Exam Review ", "description": "Final prep"},
        format="json",
    )
    assert created.status_code == 201, created.data
    collection_id = created.data["id"]
    assert created.data["name"] == "Exam Review"
    assert created.data["item_count"] == 0

    duplicate = client.post(
        CONVERSATIONS_URL + "collections/", {"name": "exam review"}, format="json"
    )
    assert duplicate.status_code == 400
    invalid = client.post(CONVERSATIONS_URL + "collections/", {"name": " "}, format="json")
    assert invalid.status_code == 400

    added = client.post(
        _message_action(message.id, "collect"), {"collection": collection_id}, format="json"
    )
    assert added.status_code == 201, added.data
    assert added.data["created"] is True
    assert added.data["item"]["message"] == message.id
    assert added.data["item"]["conversation"] == conversation.id
    assert "Pythagoras" in added.data["item"]["message_preview"]
    assert added.data["collection"]["item_count"] == 1

    again = client.post(
        _message_action(message.id, "collect"), {"collection": collection_id}, format="json"
    )
    assert again.status_code == 200
    assert again.data["created"] is False
    assert CollectionItem.objects.filter(collection_id=collection_id).count() == 1

    by_name = client.post(
        _message_action(message.id, "collect"), {"name": "Formula Sheet"}, format="json"
    )
    assert by_name.status_code == 201, by_name.data
    assert by_name.data["collection"]["name"] == "Formula Sheet"
    assert Collection.objects.filter(user=user_a, name="Formula Sheet").exists()

    missing = client.post(_message_action(message.id, "collect"), {}, format="json")
    assert missing.status_code == 400
    bad_collection = client.post(
        _message_action(message.id, "collect"), {"collection": 999999}, format="json"
    )
    assert bad_collection.status_code == 400

    listing = client.get(CONVERSATIONS_URL + "collections/").data
    assert [(row["name"], row["item_count"]) for row in listing] == [
        ("Formula Sheet", 1),
        ("Exam Review", 1),
    ]
    detail = client.get(_collection_url(collection_id))
    assert detail.status_code == 200
    assert len(detail.data["items"]) == 1
    assert detail.data["items"][0]["message"] == message.id

    client.force_login(user_b)
    assert client.get(_collection_url(collection_id)).status_code == 404
    assert client.delete(_collection_url(collection_id)).status_code == 404
    assert client.post(_message_action(message.id, "collect"), {"name": "Mine"}).status_code == 404
    own_message = _make_message(user_b)[1]
    foreign_collection = client.post(
        _message_action(own_message.id, "collect"), {"collection": collection_id}, format="json"
    )
    assert foreign_collection.status_code == 400

    client.force_login(user_a)
    assert client.delete(_collection_url(collection_id)).status_code == 204
    assert not Collection.objects.filter(pk=collection_id).exists()
    assert not CollectionItem.objects.filter(collection_id=collection_id).exists()


# ---------------------------------------------------------------------------
# Guest mode
# ---------------------------------------------------------------------------


def test_guest_chat_caps_usage_and_persists_nothing(client, seeded, settings):
    settings.GUEST_CHAT_LIMIT = 2
    first = client.post(GUEST_URL, {"content": "Explain gravity"}, format="json")
    assert first.status_code == 200, first.data
    assert first.data["provider"] == "mock"
    assert first.data["model"] == "mock/low"
    assert first.data["power"] == "low"
    assert first.data["reply"]
    assert Decimal(first.data["credits"]) > Decimal("0")
    assert first.data["limit"] == 2
    assert first.data["remaining"] == 1

    second = client.post(GUEST_URL, {"content": "Explain inertia"}, format="json")
    assert second.status_code == 200, second.data
    assert second.data["remaining"] == 0

    blocked = client.post(GUEST_URL, {"content": "One more"}, format="json")
    assert blocked.status_code == 429
    assert blocked.data["code"] == "guest_limit_reached"
    assert blocked.data["limit"] == 2
    assert blocked.data["remaining"] == 0

    assert Conversation.objects.count() == 0
    assert Message.objects.count() == 0
    assert AIRequest.objects.count() == 2
    assert User.objects.count() == 0


def test_guest_chat_is_per_ip_and_validates_content(client, seeded, settings):
    settings.GUEST_CHAT_LIMIT = 1
    invalid = client.post(GUEST_URL, {"content": "   "}, format="json")
    assert invalid.status_code == 400

    first_ip = {"REMOTE_ADDR": "10.0.0.1"}
    second_ip = {"REMOTE_ADDR": "10.0.0.2"}
    assert (
        client.post(GUEST_URL, {"content": "Hello"}, format="json", **first_ip).status_code == 200
    )
    blocked = client.post(GUEST_URL, {"content": "Again"}, format="json", **first_ip)
    assert blocked.status_code == 429
    other = client.post(GUEST_URL, {"content": "Hello"}, format="json", **second_ip)
    assert other.status_code == 200
    assert other.data["remaining"] == 0


def test_guest_chat_failure_does_not_consume_allowance(client, seeded, settings, monkeypatch):
    settings.GUEST_CHAT_LIMIT = 1

    class FailingGateway:
        def complete(self, task, messages, **kwargs):
            raise AllProvidersFailed(task=task, power="low", errors=["primary: boom"])

    monkeypatch.setattr(conversation_views, "get_gateway", lambda: FailingGateway())
    failed = client.post(GUEST_URL, {"content": "Will fail"}, format="json")
    assert failed.status_code == 503
    assert failed.data["code"] == "ai_unavailable"

    monkeypatch.setattr(conversation_views, "get_gateway", lambda: Gateway())
    success = client.post(GUEST_URL, {"content": "Now work"}, format="json")
    assert success.status_code == 200, success.data
    assert success.data["remaining"] == 0
    blocked = client.post(GUEST_URL, {"content": "Blocked"}, format="json")
    assert blocked.status_code == 429


def test_guest_chat_records_style_prompt_without_persistence(client, seeded, settings, monkeypatch):
    settings.GUEST_CHAT_LIMIT = 3
    recording = RecordingGateway()
    monkeypatch.setattr(conversation_views, "get_gateway", lambda: recording)
    response = client.post(
        GUEST_URL,
        {"content": "Explain fractions", "explanation_style": "simple"},
        format="json",
    )
    assert response.status_code == 200, response.data
    messages = recording.calls[0]["messages"]
    assert [m["role"] for m in messages] == ["system", "user"]
    assert "Explain in simple, accessible language" in messages[0]["content"]
    assert messages[1]["content"] == "Explain fractions"
    assert Conversation.objects.count() == 0
    assert Message.objects.count() == 0
    assert AIRequest.objects.get().user_id is None
