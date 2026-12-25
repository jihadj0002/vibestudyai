"""Academic domain services: course duplication and per-student progress."""

from collections import Counter, defaultdict

from django.db import transaction
from django.utils import timezone

from .models import (
    Actor,
    Course,
    CourseTopic,
    TopicPrerequisite,
    TopicProgress,
    TopicProgressEvent,
    TopicStatus,
)


@transaction.atomic
def duplicate_course(course: Course, owner, new_name: str | None = None) -> Course:
    """Clone a course with its topic tree and prerequisites for ``owner``."""
    copy = Course.objects.create(
        owner=owner,
        is_catalogue=False,
        offering=course.offering,
        name=new_name or f"{course.name} (copy)",
        code=course.code,
        description=course.description,
        credit_hours=course.credit_hours,
        objectives=course.objectives,
        outline=course.outline,
        university=course.university,
        department=course.department,
        academic_program=course.academic_program,
        semester=course.semester,
        faculty=course.faculty,
    )

    old_topics = list(course.topics.order_by("id"))
    children: dict[int | None, list[CourseTopic]] = defaultdict(list)
    for topic in old_topics:
        children[topic.parent_id].append(topic)

    mapping: dict[int, CourseTopic] = {}

    def clone_level(old_parent_id, new_parent):
        for topic in sorted(children[old_parent_id], key=lambda t: (t.position, t.id)):
            cloned = CourseTopic.objects.create(
                course=copy,
                parent=new_parent,
                title=topic.title,
                description=topic.description,
                position=topic.position,
            )
            mapping[topic.id] = cloned
            clone_level(topic.id, cloned)

    clone_level(None, None)

    for prerequisite in TopicPrerequisite.objects.filter(topic__course=course):
        if prerequisite.topic_id in mapping and prerequisite.prerequisite_id in mapping:
            TopicPrerequisite.objects.create(
                topic=mapping[prerequisite.topic_id],
                prerequisite=mapping[prerequisite.prerequisite_id],
            )
    return copy


@transaction.atomic
def set_topic_status(
    user,
    topic: CourseTopic,
    status: str,
    *,
    confidence: int | None = None,
    actor: str = Actor.STUDENT,
    note: str = "",
):
    """Set a student's topic status, appending a history event when it changes."""
    progress, created = TopicProgress.objects.select_for_update().get_or_create(
        user=user, topic=topic, defaults={"status": TopicStatus.NOT_STARTED}
    )
    old_status = progress.status
    changed_status = (created and status != TopicStatus.NOT_STARTED) or old_status != status
    changed_confidence = confidence is not None and confidence != progress.confidence

    if not changed_status and not changed_confidence:
        if not created:
            return progress, None
        progress.updated_by = actor
        if confidence is not None:
            progress.confidence = confidence
        progress.save()
        return progress, None

    progress.status = status
    if confidence is not None:
        progress.confidence = confidence
    progress.updated_by = actor
    if changed_status:
        progress.status_changed_at = timezone.now()
    progress.save()

    event = None
    if changed_status:
        event = TopicProgressEvent.objects.create(
            user=user,
            topic=topic,
            from_status="" if created else old_status,
            to_status=status,
            actor=actor,
            note=note,
        )
    return progress, event


def undo_last_status(user, topic: CourseTopic):
    """Revert the most recent status change by appending a compensating event."""
    last = (
        TopicProgressEvent.objects.for_user(user)
        .filter(topic=topic)
        .order_by("-created_at", "-id")
        .first()
    )
    if last is None:
        return None, None
    previous = last.from_status or TopicStatus.NOT_STARTED
    return set_topic_status(user, topic, previous, actor=Actor.STUDENT, note="Undo")


def progress_for_topics(user, topic_ids) -> dict[int, TopicProgress]:
    return {
        p.topic_id: p for p in TopicProgress.objects.for_user(user).filter(topic_id__in=topic_ids)
    }


def topic_rows(user, course: Course) -> list[dict]:
    """Flat topic rows for a course including the user's progress and prerequisites."""
    topics = list(course.topics.order_by("position", "id"))
    progress = progress_for_topics(user, [t.id for t in topics])
    prereq_map: dict[int, list[int]] = defaultdict(list)
    prereq_pairs = TopicPrerequisite.objects.filter(topic__course=course).values_list(
        "topic_id", "prerequisite_id"
    )
    for topic_id, prerequisite_id in prereq_pairs:
        prereq_map[topic_id].append(prerequisite_id)
    rows = []
    for topic in topics:
        record = progress.get(topic.id)
        rows.append(
            {
                "id": topic.id,
                "parent": topic.parent_id,
                "title": topic.title,
                "description": topic.description,
                "position": topic.position,
                "status": record.status if record else TopicStatus.NOT_STARTED,
                "confidence": record.confidence if record else 0,
                "updated_by": record.updated_by if record else "",
                "prerequisites": prereq_map.get(topic.id, []),
            }
        )
    return rows


def course_progress_summary(user, course: Course) -> dict:
    topic_ids = list(course.topics.values_list("id", flat=True))
    rows = Counter(
        TopicProgress.objects.for_user(user)
        .filter(topic_id__in=topic_ids)
        .values_list("status", flat=True)
    )
    counts = {status: 0 for status in TopicStatus.values}
    for status, count in rows.items():
        if status in counts:
            counts[status] = count
    untracked = max(0, len(topic_ids) - sum(counts.values()))
    counts[TopicStatus.NOT_STARTED] += untracked
    studied = len(topic_ids) - counts[TopicStatus.NOT_STARTED]
    return {
        "total": len(topic_ids),
        "studied": studied,
        "completed": counts[TopicStatus.COMPLETED],
        "counts": counts,
        "percent": round(studied / len(topic_ids) * 100) if topic_ids else 0,
    }
