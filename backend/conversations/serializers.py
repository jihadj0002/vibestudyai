from rest_framework import serializers

from academic.models import Course, CourseTopic
from ai_engine.models import Power

from .models import Conversation, Message
from .services import message_siblings, preview_text


class ConversationSerializer(serializers.ModelSerializer):
    course = serializers.PrimaryKeyRelatedField(
        queryset=Course.objects.all(), required=False, allow_null=True
    )
    topic = serializers.PrimaryKeyRelatedField(
        queryset=CourseTopic.objects.all(), required=False, allow_null=True
    )
    course_name = serializers.SerializerMethodField()
    topic_name = serializers.SerializerMethodField()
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
            "power",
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

    def validate(self, attrs):
        course = attrs.get("course", getattr(self.instance, "course", None))
        topic = attrs.get("topic", getattr(self.instance, "topic", None))
        if course is not None and topic is not None and topic.course_id != course.id:
            raise serializers.ValidationError(
                {"topic": "Topic must belong to the selected course."}
            )
        return attrs

    def get_course_name(self, obj):
        return obj.course.name if obj.course_id else ""

    def get_topic_name(self, obj):
        return obj.topic.title if obj.topic_id else ""

    def get_preview(self, obj):
        message = obj.messages.exclude(content="").order_by("-created_at", "-id").first()
        return preview_text(message.content) if message is not None else ""

    def get_message_count(self, obj):
        return obj.messages.count()


class MessageSiblingSerializer(serializers.ModelSerializer):
    preview = serializers.SerializerMethodField()

    class Meta:
        model = Message
        fields = ("id", "role", "preview", "created_at")

    def get_preview(self, obj):
        return preview_text(obj.content, max_length=80)


class MessageSerializer(serializers.ModelSerializer):
    model_id = serializers.SerializerMethodField()
    siblings = serializers.SerializerMethodField()
    sibling_index = serializers.SerializerMethodField()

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
            "created_at",
            "updated_at",
        )

    def get_model_id(self, obj):
        return obj.model.model_id if obj.model_id else ""

    def _siblings(self, obj):
        cache = self.context.setdefault("_sibling_cache", {})
        key = (obj.conversation_id, obj.parent_id, obj.role)
        if key not in cache:
            cache[key] = message_siblings(obj)
        return cache[key]

    def get_siblings(self, obj):
        return MessageSiblingSerializer(self._siblings(obj), many=True).data

    def get_sibling_index(self, obj):
        ids = [sibling.pk for sibling in self._siblings(obj)]
        return ids.index(obj.pk) if obj.pk in ids else 0


class ConversationDetailSerializer(ConversationSerializer):
    messages = serializers.SerializerMethodField()
    leaf = serializers.SerializerMethodField()

    class Meta(ConversationSerializer.Meta):
        fields = (*ConversationSerializer.Meta.fields, "messages", "leaf")

    def get_messages(self, obj):
        path = self.context.get("path") or []
        return MessageSerializer(path, many=True, context=self.context).data

    def get_leaf(self, obj):
        leaf = self.context.get("leaf")
        return leaf.pk if leaf is not None else None


class ChatRequestSerializer(serializers.Serializer):
    conversation = serializers.IntegerField(required=False)
    content = serializers.CharField(required=False, allow_blank=True, max_length=100_000)
    parent = serializers.IntegerField(required=False, allow_null=True)
    edit_of = serializers.IntegerField(required=False)
    regenerate = serializers.IntegerField(required=False)
    power = serializers.ChoiceField(choices=Power.values, required=False)
    course = serializers.IntegerField(required=False, allow_null=True)
    topic = serializers.IntegerField(required=False, allow_null=True)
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
