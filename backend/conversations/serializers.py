from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from academic.models import Course, CourseTopic
from ai_engine.models import Power

from .models import (
    Collection,
    CollectionItem,
    Conversation,
    ConversationFolder,
    ExplanationStyle,
    Message,
    MessageFeedback,
    Note,
)
from .services import message_siblings, preview_text


class ConversationSerializer(serializers.ModelSerializer):
    course = serializers.PrimaryKeyRelatedField(
        queryset=Course.objects.all(), required=False, allow_null=True
    )
    topic = serializers.PrimaryKeyRelatedField(
        queryset=CourseTopic.objects.all(), required=False, allow_null=True
    )
    folder = serializers.PrimaryKeyRelatedField(
        queryset=ConversationFolder.objects.all(), required=False, allow_null=True
    )
    explanation_style = serializers.ChoiceField(
        choices=[("", "Default"), *ExplanationStyle.choices], required=False, allow_blank=True
    )
    course_name = serializers.SerializerMethodField()
    topic_name = serializers.SerializerMethodField()
    folder_name = serializers.SerializerMethodField()
    preview = serializers.SerializerMethodField()
    message_count = serializers.SerializerMethodField()

    class Meta:
        model = Conversation
        fields = (
            "id",
            "title",
            "course",
            "course_name",
            "topic",
            "topic_name",
            "folder",
            "folder_name",
            "power",
            "explanation_style",
            "current_leaf",
            "last_message_at",
            "preview",
            "message_count",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "current_leaf",
            "last_message_at",
            "preview",
            "message_count",
            "course_name",
            "topic_name",
            "folder_name",
            "created_at",
            "updated_at",
        )

    def validate_course(self, value):
        request = self.context.get("request")
        if value is not None and request is not None:
            if not Course.objects.visible_to(request.user).filter(pk=value.pk).exists():
                raise serializers.ValidationError("Invalid course.")
        return value

    def validate_topic(self, value):
        request = self.context.get("request")
        if value is not None and request is not None:
            if not CourseTopic.objects.visible_to(request.user).filter(pk=value.pk).exists():
                raise serializers.ValidationError("Invalid topic.")
        return value

    def validate_folder(self, value):
        request = self.context.get("request")
        if value is not None and request is not None:
            if value.owner_id != request.user.id:
                raise serializers.ValidationError("Invalid folder.")
        return value

    def validate(self, attrs):
        course = attrs.get("course", getattr(self.instance, "course", None))
        topic = attrs.get("topic", getattr(self.instance, "topic", None))
        if course is not None and topic is not None and topic.course_id != course.id:
            raise serializers.ValidationError(
                {"topic": "Topic must belong to the selected course."}
            )
        return attrs

    def get_course_name(self, obj) -> str:
        return obj.course.name if obj.course_id else ""

    def get_topic_name(self, obj) -> str:
        return obj.topic.title if obj.topic_id else ""

    def get_folder_name(self, obj) -> str:
        return obj.folder.name if obj.folder_id else ""

    def get_preview(self, obj) -> str:
        message = obj.messages.exclude(content="").order_by("-created_at", "-id").first()
        return preview_text(message.content) if message is not None else ""

    def get_message_count(self, obj) -> int:
        return obj.messages.count()


class MessageSiblingSerializer(serializers.ModelSerializer):
    preview = serializers.SerializerMethodField()

    class Meta:
        model = Message
        fields = ("id", "role", "preview", "created_at")

    def get_preview(self, obj) -> str:
        return preview_text(obj.content, max_length=80)


class ConversationFolderSerializer(serializers.ModelSerializer):
    conversation_count = serializers.SerializerMethodField()

    class Meta:
        model = ConversationFolder
        fields = (
            "id",
            "name",
            "color",
            "position",
            "conversation_count",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "conversation_count", "created_at", "updated_at")

    def validate_name(self, value):
        name = " ".join((value or "").split())
        if not name:
            raise serializers.ValidationError("Folder name is required.")
        if len(name) > 80:
            raise serializers.ValidationError("Folder name must be at most 80 characters.")
        request = self.context.get("request")
        if request is not None and request.user.is_authenticated:
            queryset = ConversationFolder.objects.filter(owner=request.user, name__iexact=name)
            if self.instance is not None:
                queryset = queryset.exclude(pk=self.instance.pk)
            if queryset.exists():
                raise serializers.ValidationError("You already have a folder with this name.")
        return name

    def create(self, validated_data):
        owner = validated_data.pop("owner")
        if "position" not in validated_data:
            last = ConversationFolder.objects.filter(owner=owner).order_by("-position").first()
            validated_data["position"] = (last.position + 10) if last is not None else 0
        return ConversationFolder.objects.create(owner=owner, **validated_data)

    def get_conversation_count(self, obj) -> int:
        return obj.conversations.count()


class GuestChatSerializer(serializers.Serializer):
    content = serializers.CharField(max_length=4000)
    explanation_style = serializers.ChoiceField(
        choices=[("", "Default"), *ExplanationStyle.choices], required=False, allow_blank=True
    )

    def validate_content(self, value):
        content = (value or "").strip()
        if not content:
            raise serializers.ValidationError("Message content is required.")
        return content


class MessageSerializer(serializers.ModelSerializer):
    model_id = serializers.SerializerMethodField()
    siblings = serializers.SerializerMethodField()
    sibling_index = serializers.SerializerMethodField()
    bookmarked = serializers.SerializerMethodField()
    rating = serializers.SerializerMethodField()
    reported = serializers.SerializerMethodField()

    class Meta:
        model = Message
        fields = (
            "id",
            "conversation",
            "parent",
            "role",
            "content",
            "status",
            "model_id",
            "provider",
            "prompt_tokens",
            "completion_tokens",
            "cost_usd",
            "credits",
            "error",
            "siblings",
            "sibling_index",
            "bookmarked",
            "rating",
            "reported",
            "created_at",
            "updated_at",
        )

    def get_model_id(self, obj) -> str:
        return obj.model.model_id if obj.model_id else ""

    def _siblings(self, obj):
        cache = self.context.setdefault("_sibling_cache", {})
        key = (obj.conversation_id, obj.parent_id, obj.role)
        if key not in cache:
            cache[key] = message_siblings(obj)
        return cache[key]

    @extend_schema_field(MessageSiblingSerializer(many=True))
    def get_siblings(self, obj):
        return MessageSiblingSerializer(self._siblings(obj), many=True).data

    def get_sibling_index(self, obj) -> int:
        ids = [sibling.pk for sibling in self._siblings(obj)]
        return ids.index(obj.pk) if obj.pk in ids else 0

    def _feedback(self, obj):
        request = self.context.get("request")
        user = getattr(request, "user", None)
        if user is None or not getattr(user, "is_authenticated", False):
            return None
        cache = self.context.setdefault("_feedback_cache", {})
        if obj.pk not in cache:
            cache[obj.pk] = MessageFeedback.objects.filter(user=user, message_id=obj.pk).first()
        return cache[obj.pk]

    def get_bookmarked(self, obj) -> bool:
        request = self.context.get("request")
        user = getattr(request, "user", None)
        if user is None or not getattr(user, "is_authenticated", False):
            return False
        cache = self.context.setdefault("_bookmark_cache", {})
        if obj.pk not in cache:
            cache[obj.pk] = obj.bookmarks.filter(user=user).exists()
        return cache[obj.pk]

    def get_rating(self, obj) -> str:
        feedback = self._feedback(obj)
        return feedback.rating if feedback is not None else ""

    def get_reported(self, obj) -> bool:
        feedback = self._feedback(obj)
        return bool(feedback is not None and feedback.reported_at is not None)


class CollectionSerializer(serializers.ModelSerializer):
    item_count = serializers.SerializerMethodField()

    class Meta:
        model = Collection
        fields = (
            "id",
            "name",
            "description",
            "item_count",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "item_count", "created_at", "updated_at")

    def validate_name(self, value):
        name = " ".join((value or "").split())
        if not name:
            raise serializers.ValidationError("Collection name is required.")
        if len(name) > 100:
            raise serializers.ValidationError("Collection name must be at most 100 characters.")
        request = self.context.get("request")
        if request is not None and request.user.is_authenticated:
            queryset = Collection.objects.filter(user=request.user, name__iexact=name)
            if self.instance is not None:
                queryset = queryset.exclude(pk=self.instance.pk)
            if queryset.exists():
                raise serializers.ValidationError("You already have a collection with this name.")
        return name

    def create(self, validated_data):
        user = validated_data.pop("user")
        return Collection.objects.create(user=user, **validated_data)

    def get_item_count(self, obj) -> int:
        return obj.items.count()


class CollectionItemSerializer(serializers.ModelSerializer):
    message_preview = serializers.SerializerMethodField()
    message_role = serializers.CharField(source="message.role", read_only=True)
    conversation = serializers.IntegerField(source="message.conversation_id", read_only=True)

    class Meta:
        model = CollectionItem
        fields = (
            "id",
            "message",
            "message_preview",
            "message_role",
            "conversation",
            "created_at",
        )

    def get_message_preview(self, obj) -> str:
        return preview_text(obj.message.content, max_length=240)


class CollectionDetailSerializer(CollectionSerializer):
    items = CollectionItemSerializer(many=True, read_only=True)

    class Meta(CollectionSerializer.Meta):
        fields = (*CollectionSerializer.Meta.fields, "items")


class NoteSerializer(serializers.ModelSerializer):
    message_preview = serializers.SerializerMethodField()

    class Meta:
        model = Note
        fields = (
            "id",
            "message",
            "message_preview",
            "collection",
            "title",
            "content",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "message",
            "message_preview",
            "collection",
            "created_at",
            "updated_at",
        )

    def get_message_preview(self, obj) -> str:
        return preview_text(obj.message.content, max_length=160) if obj.message_id else ""


class ConversationDetailSerializer(ConversationSerializer):
    messages = serializers.SerializerMethodField()
    leaf = serializers.SerializerMethodField()

    class Meta(ConversationSerializer.Meta):
        fields = (*ConversationSerializer.Meta.fields, "messages", "leaf")

    @extend_schema_field(MessageSerializer(many=True))
    def get_messages(self, obj):
        path = self.context.get("path") or []
        return MessageSerializer(path, many=True, context=self.context).data

    @extend_schema_field(serializers.IntegerField(allow_null=True))
    def get_leaf(self, obj):
        leaf = self.context.get("leaf")
        return leaf.pk if leaf is not None else None


class StopResponseSerializer(serializers.Serializer):
    message = MessageSerializer()


class ChatResponseSerializer(serializers.Serializer):
    conversation = ConversationSerializer()
    user_message = MessageSerializer(allow_null=True)
    assistant_message = MessageSerializer()
    stream_url = serializers.CharField()


class BookmarkRequestSerializer(serializers.Serializer):
    bookmarked = serializers.BooleanField(required=False)


class BookmarkResponseSerializer(serializers.Serializer):
    bookmarked = serializers.BooleanField()
    message = serializers.IntegerField()


class RateRequestSerializer(serializers.Serializer):
    rating = serializers.ChoiceField(
        choices=[("", "Clear"), ("up", "Helpful"), ("down", "Not helpful")]
    )


class RateResponseSerializer(serializers.Serializer):
    rating = serializers.CharField(allow_blank=True)
    message = serializers.IntegerField()


class ReportRequestSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=2000)


class ReportResponseSerializer(serializers.Serializer):
    reported = serializers.BooleanField()
    message = serializers.IntegerField()
    reason = serializers.CharField()
    reported_at = serializers.DateTimeField()


class MessageNoteRequestSerializer(serializers.Serializer):
    title = serializers.CharField(required=False, allow_blank=True, max_length=200)
    content = serializers.CharField(required=False, allow_blank=True)
    collection = serializers.IntegerField(required=False, allow_null=True)
    collection_id = serializers.IntegerField(required=False, allow_null=True)


class CollectRequestSerializer(serializers.Serializer):
    collection = serializers.IntegerField(required=False, allow_null=True)
    collection_id = serializers.IntegerField(required=False, allow_null=True)
    name = serializers.CharField(required=False, allow_blank=True, max_length=100)


class CollectResponseSerializer(serializers.Serializer):
    created = serializers.BooleanField()
    item = CollectionItemSerializer()
    collection = CollectionSerializer()


class GuestChatResponseSerializer(serializers.Serializer):
    reply = serializers.CharField()
    provider = serializers.CharField()
    model = serializers.CharField()
    power = serializers.CharField()
    credits = serializers.CharField()
    limit = serializers.IntegerField()
    remaining = serializers.IntegerField()


class ChatRequestSerializer(serializers.Serializer):
    conversation = serializers.IntegerField(required=False)
    content = serializers.CharField(required=False, allow_blank=True, max_length=100_000)
    parent = serializers.IntegerField(required=False, allow_null=True)
    edit_of = serializers.IntegerField(required=False)
    regenerate = serializers.IntegerField(required=False)
    power = serializers.ChoiceField(choices=Power.values, required=False)
    course = serializers.IntegerField(required=False, allow_null=True)
    topic = serializers.IntegerField(required=False, allow_null=True)
    folder = serializers.IntegerField(required=False, allow_null=True)
    explanation_style = serializers.ChoiceField(
        choices=[("", "Default"), *ExplanationStyle.choices], required=False, allow_blank=True
    )
    title = serializers.CharField(required=False, allow_blank=True, max_length=120)

    def validate(self, attrs):
        edit_of = attrs.get("edit_of")
        regenerate = attrs.get("regenerate")
        if edit_of and regenerate:
            raise serializers.ValidationError("Use either edit_of or regenerate, not both.")
        if (edit_of or regenerate) and "parent" in attrs:
            raise serializers.ValidationError(
                {"parent": "parent cannot be combined with edit_of or regenerate."}
            )
        if (edit_of or regenerate) and not attrs.get("conversation"):
            raise serializers.ValidationError(
                {"conversation": "Conversation is required for edit or regenerate."}
            )
        if not regenerate:
            content = (attrs.get("content") or "").strip()
            if not content:
                raise serializers.ValidationError({"content": "Message content is required."})
            attrs["content"] = content
        return attrs
