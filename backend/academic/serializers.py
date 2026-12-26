from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from .models import (
    Course,
    CourseTopic,
    CrossCourseTopicLink,
    StudentCourse,
    TopicPrerequisite,
    TopicProgress,
    TopicProgressEvent,
    TopicStatus,
)
from .services import course_progress_summary, topic_rows


class TopicRowSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    parent = serializers.IntegerField(allow_null=True)
    title = serializers.CharField()
    description = serializers.CharField(allow_blank=True)
    position = serializers.IntegerField()
    status = serializers.ChoiceField(choices=TopicStatus.choices)
    confidence = serializers.IntegerField()
    updated_by = serializers.CharField(allow_blank=True)
    prerequisites = serializers.ListField(child=serializers.IntegerField())


class CatalogueSelectionSerializer(serializers.Serializer):
    course = serializers.IntegerField()
    is_selected = serializers.BooleanField()


class CourseSerializer(serializers.ModelSerializer):
    owner = serializers.PrimaryKeyRelatedField(read_only=True)
    is_catalogue = serializers.BooleanField(read_only=True)
    is_selected = serializers.SerializerMethodField()
    topic_count = serializers.SerializerMethodField()
    progress = serializers.SerializerMethodField()

    class Meta:
        model = Course
        fields = (
            "id",
            "owner",
            "is_catalogue",
            "is_selected",
            "offering",
            "name",
            "code",
            "description",
            "credit_hours",
            "objectives",
            "outline",
            "university",
            "department",
            "academic_program",
            "semester",
            "faculty",
            "topic_count",
            "progress",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "owner", "is_catalogue", "created_at", "updated_at")

    def validate_offering(self, value):
        if value is not None and not value.course.is_catalogue:
            raise serializers.ValidationError("Offering must belong to a catalogue course.")
        return value

    def validate(self, attrs):
        # Creating a personal course with an offering inherits missing context
        # from the official catalogue course/offering when available.
        if self.instance is None and attrs.get("offering") is not None:
            offering = attrs["offering"]
            base = offering.course
            inherited = {
                "code": base.code,
                "university": base.university,
                "department": base.department,
                "academic_program": base.academic_program,
                "semester": offering.semester or base.semester,
                "faculty": offering.faculty or base.faculty,
            }
            for field, value in inherited.items():
                if attrs.get(field) is None and value is not None:
                    attrs[field] = value
        return attrs

    def create(self, validated_data):
        request = self.context["request"]
        return Course.objects.create(owner=request.user, is_catalogue=False, **validated_data)

    def get_is_selected(self, obj) -> bool:
        selected_ids = self.context.get("selected_ids")
        if selected_ids is not None:
            return obj.pk in selected_ids
        user = self.context["request"].user
        return StudentCourse.objects.filter(user=user, course=obj).exists()

    def get_topic_count(self, obj) -> int:
        return obj.topics.count()

    def get_progress(self, obj) -> dict:
        return course_progress_summary(self.context["request"].user, obj)


class CourseDuplicateSerializer(CourseSerializer):
    topics_cloned = serializers.IntegerField()

    class Meta(CourseSerializer.Meta):
        fields = (*CourseSerializer.Meta.fields, "topics_cloned")


class CourseDetailSerializer(CourseSerializer):
    topics = serializers.SerializerMethodField()

    class Meta(CourseSerializer.Meta):
        fields = (*CourseSerializer.Meta.fields, "topics")

    @extend_schema_field(TopicRowSerializer(many=True))
    def get_topics(self, obj):
        return topic_rows(self.context["request"].user, obj)


class TopicSerializer(serializers.ModelSerializer):
    course = serializers.PrimaryKeyRelatedField(read_only=True)
    parent = serializers.PrimaryKeyRelatedField(
        queryset=CourseTopic.objects.all(), required=False, allow_null=True
    )

    class Meta:
        model = CourseTopic
        fields = (
            "id",
            "course",
            "parent",
            "title",
            "description",
            "position",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "course", "created_at", "updated_at")

    def validate_parent(self, value):
        course = self.context.get("course") or getattr(self.instance, "course", None)
        if value is None:
            return value
        if course is not None and value.course_id != course.id:
            raise serializers.ValidationError("Parent topic must belong to the same course.")
        if self.instance is not None:
            if value.pk == self.instance.pk:
                raise serializers.ValidationError("A topic cannot be its own parent.")
            seen = {self.instance.pk}
            ancestor = value
            while ancestor is not None:
                if ancestor.pk in seen:
                    raise serializers.ValidationError("Topic hierarchy cannot contain a cycle.")
                seen.add(ancestor.pk)
                ancestor = ancestor.parent
        return value


class TopicProgressUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=TopicStatus.choices)
    confidence = serializers.IntegerField(
        min_value=0, max_value=100, required=False, allow_null=True
    )
    note = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")


class TopicProgressEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = TopicProgressEvent
        fields = ("id", "from_status", "to_status", "actor", "note", "created_at")


class TopicProgressPayloadSerializer(serializers.Serializer):
    topic = serializers.IntegerField()
    status = serializers.ChoiceField(choices=TopicStatus.choices)
    confidence = serializers.IntegerField()
    updated_by = serializers.CharField(allow_blank=True)
    updated_at = serializers.DateTimeField(allow_null=True)
    history = TopicProgressEventSerializer(many=True)


class TopicDetailSerializer(TopicSerializer):
    progress = TopicProgressPayloadSerializer()
    prerequisites = serializers.ListField(child=serializers.IntegerField())

    class Meta(TopicSerializer.Meta):
        fields = (*TopicSerializer.Meta.fields, "progress", "prerequisites")


class TopicPrerequisiteSerializer(serializers.ModelSerializer):
    prerequisite = serializers.PrimaryKeyRelatedField(queryset=CourseTopic.objects.all())

    class Meta:
        model = TopicPrerequisite
        fields = ("id", "topic", "prerequisite", "created_at")
        read_only_fields = ("id", "topic", "created_at")

    def validate_prerequisite(self, value):
        topic = self.context["topic"]
        if value.pk == topic.pk:
            raise serializers.ValidationError("A topic cannot require itself.")
        if value.course_id != topic.course_id:
            raise serializers.ValidationError("Prerequisite must belong to the same course.")
        if TopicPrerequisite.objects.filter(topic=topic, prerequisite=value).exists():
            raise serializers.ValidationError("This prerequisite already exists.")
        if self._creates_cycle(topic, value):
            raise serializers.ValidationError("This prerequisite would create a cycle.")
        return value

    @staticmethod
    def _creates_cycle(topic, prerequisite) -> bool:
        stack = [prerequisite.pk]
        seen: set[int] = set()
        while stack:
            current = stack.pop()
            if current == topic.pk:
                return True
            if current in seen:
                continue
            seen.add(current)
            stack.extend(
                TopicPrerequisite.objects.filter(topic_id=current).values_list(
                    "prerequisite_id", flat=True
                )
            )
        return False


class CrossCourseTopicLinkSerializer(serializers.ModelSerializer):
    owner = serializers.PrimaryKeyRelatedField(read_only=True)
    from_topic = serializers.PrimaryKeyRelatedField(queryset=CourseTopic.objects.all())
    to_topic = serializers.PrimaryKeyRelatedField(queryset=CourseTopic.objects.all())

    class Meta:
        model = CrossCourseTopicLink
        fields = ("id", "owner", "from_topic", "to_topic", "note", "created_at")
        read_only_fields = ("id", "owner", "created_at")

    def validate(self, attrs):
        user = self.context["request"].user
        from_topic = attrs.get("from_topic") or getattr(self.instance, "from_topic", None)
        to_topic = attrs.get("to_topic") or getattr(self.instance, "to_topic", None)
        if from_topic is None or to_topic is None:
            return attrs
        if from_topic.pk == to_topic.pk:
            raise serializers.ValidationError({"to_topic": "Cannot link a topic to itself."})
        if from_topic.course_id == to_topic.course_id:
            raise serializers.ValidationError(
                "Cross-course links must connect topics in different courses."
            )
        visible_ids = set(
            CourseTopic.objects.visible_to(user)
            .filter(pk__in=[from_topic.pk, to_topic.pk])
            .values_list("id", flat=True)
        )
        if len(visible_ids) != 2:
            raise serializers.ValidationError("You can only link topics you can access.")
        existing = CrossCourseTopicLink.objects.for_user(user).filter(
            from_topic=from_topic, to_topic=to_topic
        )
        if self.instance is not None:
            existing = existing.exclude(pk=self.instance.pk)
        if existing.exists():
            raise serializers.ValidationError("This link already exists.")
        return attrs


class StudentCourseSerializer(serializers.ModelSerializer):
    course_name = serializers.CharField(source="course.name", read_only=True)

    class Meta:
        model = StudentCourse
        fields = ("id", "course", "course_name", "is_pinned", "added_at")
        read_only_fields = ("id", "course", "course_name", "added_at")


def progress_payload(user, topic: CourseTopic) -> dict:
    progress = TopicProgress.objects.for_user(user).filter(topic=topic).first()
    history = (
        TopicProgressEvent.objects.for_user(user)
        .filter(topic=topic)
        .order_by("-created_at", "-id")[:20]
    )
    return {
        "topic": topic.pk,
        "status": progress.status if progress else TopicStatus.NOT_STARTED,
        "confidence": progress.confidence if progress else 0,
        "updated_by": progress.updated_by if progress else "",
        "updated_at": progress.updated_at if progress else None,
        "history": TopicProgressEventSerializer(history, many=True).data,
    }
