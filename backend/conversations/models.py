"""Conversations and the branching message tree."""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from ai_engine.models import Power
from core.models import OwnedModel, OwnershipQuerySet


class MessageRole(models.TextChoices):
    SYSTEM = "system", "System"
    USER = "user", "User"
    ASSISTANT = "assistant", "Assistant"


class ExplanationStyle(models.TextChoices):
    SIMPLE = "simple", "Simple explanation"
    DETAILED = "detailed", "Detailed explanation"
    FACULTY = "faculty", "Faculty-style explanation"
    DERIVATION = "derivation", "Mathematical derivation"
    EXAM = "exam", "Exam-oriented explanation"
    REVISION_NOTES = "revision_notes", "Short revision notes"
    ANALOGIES = "analogies", "Examples and analogies"


class MessageRating(models.TextChoices):
    UP = "up", "Helpful"
    DOWN = "down", "Not helpful"


class MessageStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    STREAMING = "streaming", "Streaming"
    COMPLETE = "complete", "Complete"
    STOPPED = "stopped", "Stopped"
    ERROR = "error", "Error"


class MessageQuerySet(OwnershipQuerySet):
    owner_field = "conversation__owner"


class ConversationFolder(models.Model):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="conversation_folders",
    )
    name = models.CharField(max_length=80)
    color = models.CharField(max_length=20, blank=True, default="")
    position = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["position", "name", "id"]
        constraints = [
            models.UniqueConstraint(fields=["owner", "name"], name="conv_unique_folder_name"),
        ]

    def __str__(self) -> str:
        return self.name


class Conversation(OwnedModel):
    """A chat thread owned by one student.

    Messages form a tree (``Message.parent``). The active branch ends at
    ``current_leaf``; branches stay reachable so edits and regenerations never
    destroy earlier versions.
    """

    title = models.CharField(max_length=120, blank=True, default="")
    course = models.ForeignKey(
        "academic.Course",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="conversations",
    )
    topic = models.ForeignKey(
        "academic.CourseTopic",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="conversations",
    )
    folder = models.ForeignKey(
        ConversationFolder,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="conversations",
    )
    power = models.CharField(max_length=10, choices=Power.choices, default=Power.AUTO.value)
    explanation_style = models.CharField(
        max_length=24, choices=ExplanationStyle.choices, blank=True, default=""
    )
    current_leaf = models.ForeignKey(
        "conversations.Message",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
    )
    last_message_at = models.DateTimeField(null=True, blank=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at", "-id"]
        indexes = [
            models.Index(fields=["owner", "-updated_at"], name="conv_owner_recent"),
        ]

    def __str__(self) -> str:
        return self.title or f"Conversation {self.pk}"


class Message(models.Model):
    conversation = models.ForeignKey(
        Conversation, on_delete=models.CASCADE, related_name="messages"
    )
    parent = models.ForeignKey(
        "self",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="children",
    )
    role = models.CharField(max_length=16, choices=MessageRole.choices)
    content = models.TextField(blank=True, default="")
    status = models.CharField(
        max_length=16,
        choices=MessageStatus.choices,
        default=MessageStatus.COMPLETE,
    )
    cancel_requested = models.BooleanField(default=False)
    model = models.ForeignKey(
        "ai_engine.AIModel",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="messages",
    )
    provider = models.CharField(max_length=30, blank=True, default="")
    prompt_tokens = models.PositiveIntegerField(default=0)
    completion_tokens = models.PositiveIntegerField(default=0)
    cost_usd = models.DecimalField(max_digits=12, decimal_places=6, default=0)
    credits = models.DecimalField(max_digits=14, decimal_places=6, default=0)
    ai_request = models.ForeignKey(
        "ai_engine.AIRequest",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="messages",
    )
    error = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = MessageQuerySet.as_manager()

    class Meta:
        ordering = ["created_at", "id"]
        indexes = [
            models.Index(fields=["conversation", "parent", "created_at"], name="conv_msg_parent"),
        ]

    def __str__(self) -> str:
        preview = " ".join((self.content or "").split())[:40]
        return f"{self.role}: {preview}" if preview else f"{self.role} ({self.status})"

    def clean(self) -> None:
        super().clean()
        if self.parent_id is None:
            return
        if self.pk and self.parent_id == self.pk:
            raise ValidationError({"parent": "A message cannot be its own parent."})
        if self.conversation_id and self.parent.conversation_id != self.conversation_id:
            raise ValidationError({"parent": "Parent must belong to the same conversation."})
        seen: set[int] = {self.pk} if self.pk else set()
        node = self.parent
        while node is not None:
            if node.pk in seen:
                raise ValidationError({"parent": "Message tree cannot contain a cycle."})
            seen.add(node.pk)
            node = node.parent


class MessageBookmark(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="message_bookmarks"
    )
    message = models.ForeignKey(Message, on_delete=models.CASCADE, related_name="bookmarks")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "message"], name="conv_unique_message_bookmark"
            ),
        ]

    def __str__(self) -> str:
        return f"Bookmark({self.user_id}, {self.message_id})"


class MessageFeedback(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="message_feedback"
    )
    message = models.ForeignKey(Message, on_delete=models.CASCADE, related_name="feedback")
    rating = models.CharField(max_length=8, choices=MessageRating.choices, blank=True, default="")
    reported_at = models.DateTimeField(null=True, blank=True)
    report_reason = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "message"], name="conv_unique_message_feedback"
            ),
        ]

    def __str__(self) -> str:
        return f"Feedback({self.user_id}, {self.message_id}, {self.rating or 'reported'})"


class Collection(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="study_collections"
    )
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at", "id"]
        constraints = [
            models.UniqueConstraint(fields=["user", "name"], name="conv_unique_collection_name"),
        ]

    def __str__(self) -> str:
        return self.name


class CollectionItem(models.Model):
    collection = models.ForeignKey(Collection, on_delete=models.CASCADE, related_name="items")
    message = models.ForeignKey(Message, on_delete=models.CASCADE, related_name="collection_items")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["collection", "message"], name="conv_unique_collection_item"
            ),
        ]

    def __str__(self) -> str:
        return f"CollectionItem({self.collection_id}, {self.message_id})"


class Note(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="study_notes"
    )
    message = models.ForeignKey(
        Message, on_delete=models.SET_NULL, null=True, blank=True, related_name="notes"
    )
    collection = models.ForeignKey(
        Collection, on_delete=models.SET_NULL, null=True, blank=True, related_name="notes"
    )
    title = models.CharField(max_length=200)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self) -> str:
        return self.title
