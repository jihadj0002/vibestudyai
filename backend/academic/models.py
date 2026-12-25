"""Academic structure: catalogue, personal courses, topic trees and progress."""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q

from core.models import OwnershipQuerySet


class TopicStatus(models.TextChoices):
    NOT_STARTED = "not_started", "Not started"
    LEARNING = "learning", "Learning"
    PRACTICING = "practicing", "Practicing"
    NEEDS_REVISION = "needs_revision", "Needs revision"
    UNDERSTOOD = "understood", "Understood"
    COMPLETED = "completed", "Completed"


class Actor(models.TextChoices):
    STUDENT = "student", "Student"
    AI = "ai", "AI"


# ---------------------------------------------------------------------------
# Shared catalogue (admin-managed)
# ---------------------------------------------------------------------------


class University(models.Model):
    name = models.CharField(max_length=255, unique=True)
    code = models.CharField(max_length=32, blank=True, default="")
    country = models.CharField(max_length=100, blank=True, default="")
    city = models.CharField(max_length=100, blank=True, default="")
    website = models.URLField(blank=True, default="")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Department(models.Model):
    university = models.ForeignKey(University, on_delete=models.CASCADE, related_name="departments")
    name = models.CharField(max_length=255)
    code = models.CharField(max_length=32, blank=True, default="")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["university__name", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["university", "name"], name="uniq_department_name_per_university"
            )
        ]

    def __str__(self):
        return f"{self.university.code or self.university.name} · {self.name}"


class AcademicProgram(models.Model):
    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name="programs")
    name = models.CharField(max_length=255)
    code = models.CharField(max_length=32, blank=True, default="")
    degree_level = models.CharField(max_length=50, blank=True, default="")
    total_semesters = models.PositiveSmallIntegerField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["department__name", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["department", "name"], name="uniq_program_name_per_department"
            )
        ]

    def __str__(self):
        return self.name


class Semester(models.Model):
    academic_program = models.ForeignKey(
        AcademicProgram, on_delete=models.CASCADE, related_name="semesters"
    )
    number = models.PositiveSmallIntegerField()
    label = models.CharField(max_length=100, blank=True, default="")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["academic_program__name", "number"]
        constraints = [
            models.UniqueConstraint(
                fields=["academic_program", "number"], name="uniq_semester_number_per_program"
            )
        ]

    def __str__(self):
        return self.label or f"Semester {self.number}"


class Faculty(models.Model):
    name = models.CharField(max_length=255)
    department = models.ForeignKey(
        Department, on_delete=models.SET_NULL, null=True, blank=True, related_name="faculty"
    )
    designation = models.CharField(max_length=120, blank=True, default="")
    email = models.EmailField(blank=True, default="")
    bio = models.TextField(blank=True, default="")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "faculty"

    def __str__(self):
        return self.name


# ---------------------------------------------------------------------------
# Courses: shared catalogue and student-owned personal courses
# ---------------------------------------------------------------------------


class CourseQuerySet(OwnershipQuerySet):
    def visible_to(self, user):
        if not getattr(user, "is_authenticated", False):
            return self.none()
        return self.filter(Q(owner=user) | Q(is_catalogue=True, owner__isnull=True))


class Course(models.Model):
    """A course known to the platform.

    ``is_catalogue=True`` rows are the shared source of courses (owner null).
    A student creates a personal course (``owner`` set) or selects a catalogue
    course through ``StudentCourse``. Personal courses may link to a catalogue
    offering to inherit context.
    """

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="owned_courses",
    )
    is_catalogue = models.BooleanField(default=False)
    offering = models.ForeignKey(
        "academic.CourseOffering",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="personal_courses",
    )
    name = models.CharField(max_length=255)
    code = models.CharField(max_length=64, blank=True, default="")
    description = models.TextField(blank=True, default="")
    credit_hours = models.DecimalField(max_digits=4, decimal_places=1, null=True, blank=True)
    objectives = models.TextField(blank=True, default="")
    outline = models.TextField(blank=True, default="")
    university = models.ForeignKey(
        University, on_delete=models.SET_NULL, null=True, blank=True, related_name="courses"
    )
    department = models.ForeignKey(
        Department, on_delete=models.SET_NULL, null=True, blank=True, related_name="courses"
    )
    academic_program = models.ForeignKey(
        AcademicProgram, on_delete=models.SET_NULL, null=True, blank=True, related_name="courses"
    )
    semester = models.ForeignKey(
        Semester, on_delete=models.SET_NULL, null=True, blank=True, related_name="courses"
    )
    faculty = models.ForeignKey(
        Faculty, on_delete=models.SET_NULL, null=True, blank=True, related_name="courses"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = CourseQuerySet.as_manager()

    class Meta:
        ordering = ["name", "id"]
        constraints = [
            models.CheckConstraint(
                condition=(
                    (Q(is_catalogue=True) & Q(owner__isnull=True))
                    | (Q(is_catalogue=False) & Q(owner__isnull=False))
                ),
                name="course_catalogue_or_owned",
            )
        ]

    def __str__(self):
        return self.name


class CourseOffering(models.Model):
    """An official instance of a catalogue course in a term."""

    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="offerings")
    semester = models.ForeignKey(
        Semester, on_delete=models.SET_NULL, null=True, blank=True, related_name="offerings"
    )
    academic_year = models.CharField(max_length=20, blank=True, default="")
    section = models.CharField(max_length=20, blank=True, default="")
    faculty = models.ForeignKey(
        Faculty, on_delete=models.SET_NULL, null=True, blank=True, related_name="offerings"
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["course__name", "academic_year", "section"]
        constraints = [
            models.UniqueConstraint(
                fields=["course", "semester", "academic_year", "section"],
                name="uniq_offering_slot",
            )
        ]

    def __str__(self):
        slot = " ".join(p for p in (self.academic_year, self.section) if p)
        return f"{self.course.name} ({slot})" if slot else self.course.name


class StudentCourse(models.Model):
    """A catalogue course selected (enrolled) by a student."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="student_courses"
    )
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="student_courses")
    is_pinned = models.BooleanField(default=False)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-is_pinned", "-added_at"]
        constraints = [
            models.UniqueConstraint(fields=["user", "course"], name="uniq_student_course")
        ]

    def __str__(self):
        return f"{self.user} · {self.course}"


# ---------------------------------------------------------------------------
# Topic tree and relations
# ---------------------------------------------------------------------------


class TopicQuerySet(OwnershipQuerySet):
    owner_field = "course__owner"

    def visible_to(self, user):
        if not getattr(user, "is_authenticated", False):
            return self.none()
        return self.filter(
            Q(course__owner=user) | Q(course__is_catalogue=True, course__owner__isnull=True)
        )


class CourseTopic(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="topics")
    parent = models.ForeignKey(
        "self", on_delete=models.CASCADE, null=True, blank=True, related_name="children"
    )
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, default="")
    position = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = TopicQuerySet.as_manager()

    class Meta:
        ordering = ["position", "id"]

    def __str__(self):
        return self.title

    def clean(self):
        super().clean()
        if not self.parent_id:
            return
        if self.pk and self.parent_id == self.pk:
            raise ValidationError({"parent": "A topic cannot be its own parent."})
        if self.parent.course_id != self.course_id:
            raise ValidationError({"parent": "Parent topic must belong to the same course."})
        seen = {self.pk} if self.pk else set()
        ancestor = self.parent
        while ancestor is not None:
            if ancestor.pk in seen:
                raise ValidationError({"parent": "Topic hierarchy cannot contain a cycle."})
            seen.add(ancestor.pk)
            ancestor = ancestor.parent


class TopicPrerequisite(models.Model):
    topic = models.ForeignKey(CourseTopic, on_delete=models.CASCADE, related_name="prerequisites")
    prerequisite = models.ForeignKey(
        CourseTopic, on_delete=models.CASCADE, related_name="dependents"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(
                fields=["topic", "prerequisite"], name="uniq_topic_prerequisite"
            ),
            models.CheckConstraint(
                condition=~Q(topic=models.F("prerequisite")),
                name="topic_prerequisite_not_self",
            ),
        ]

    def __str__(self):
        return f"{self.prerequisite} → {self.topic}"

    def clean(self):
        super().clean()
        if not self.topic_id or not self.prerequisite_id:
            return
        if self.topic_id == self.prerequisite_id:
            raise ValidationError({"prerequisite": "A topic cannot require itself."})
        if self.prerequisite.course_id != self.topic.course_id:
            raise ValidationError({"prerequisite": "Prerequisite must belong to the same course."})


class CrossCourseTopicLink(models.Model):
    """A student-defined link between related topics in different courses."""

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="topic_links"
    )
    from_topic = models.ForeignKey(CourseTopic, on_delete=models.CASCADE, related_name="links_out")
    to_topic = models.ForeignKey(CourseTopic, on_delete=models.CASCADE, related_name="links_in")
    note = models.CharField(max_length=255, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    objects = OwnershipQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "from_topic", "to_topic"], name="uniq_cross_course_topic_link"
            ),
            models.CheckConstraint(
                condition=~Q(from_topic=models.F("to_topic")),
                name="topic_link_not_self",
            ),
        ]

    def __str__(self):
        return f"{self.from_topic} → {self.to_topic}"


# ---------------------------------------------------------------------------
# Per-student progress (status, confidence and append-only history)
# ---------------------------------------------------------------------------


class TopicProgressQuerySet(OwnershipQuerySet):
    owner_field = "user"


class TopicProgressEventQuerySet(OwnershipQuerySet):
    owner_field = "user"


class TopicProgress(models.Model):
    """A student's current understanding of one topic."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="topic_progress"
    )
    topic = models.ForeignKey(
        CourseTopic, on_delete=models.CASCADE, related_name="progress_records"
    )
    status = models.CharField(
        max_length=20, choices=TopicStatus.choices, default=TopicStatus.NOT_STARTED
    )
    confidence = models.PositiveSmallIntegerField(
        default=0, validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    updated_by = models.CharField(max_length=16, choices=Actor.choices, default=Actor.STUDENT)
    status_changed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = TopicProgressQuerySet.as_manager()

    class Meta:
        ordering = ["topic__position", "topic_id"]
        constraints = [
            models.UniqueConstraint(fields=["user", "topic"], name="uniq_topic_progress_per_user")
        ]

    def __str__(self):
        return f"{self.user} · {self.topic}: {self.status}"


class TopicProgressEvent(models.Model):
    """Append-only history of progress changes so updates stay reversible."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="topic_progress_events"
    )
    topic = models.ForeignKey(CourseTopic, on_delete=models.CASCADE, related_name="progress_events")
    from_status = models.CharField(
        max_length=20, choices=TopicStatus.choices, blank=True, default=""
    )
    to_status = models.CharField(max_length=20, choices=TopicStatus.choices)
    actor = models.CharField(max_length=16, choices=Actor.choices, default=Actor.STUDENT)
    note = models.CharField(max_length=255, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    objects = TopicProgressEventQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"{self.topic}: {self.from_status or '—'} → {self.to_status}"
