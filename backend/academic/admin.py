from django.contrib import admin

from .models import (
    AcademicProgram,
    Course,
    CourseOffering,
    CourseTopic,
    CrossCourseTopicLink,
    Department,
    Faculty,
    Semester,
    StudentCourse,
    TopicPrerequisite,
    TopicProgress,
    TopicProgressEvent,
    University,
)


@admin.register(University)
class UniversityAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "country", "is_active")
    search_fields = ("name", "code")


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ("name", "university", "code", "is_active")
    list_filter = ("university", "is_active")
    search_fields = ("name", "code")


@admin.register(AcademicProgram)
class AcademicProgramAdmin(admin.ModelAdmin):
    list_display = ("name", "department", "degree_level", "is_active")
    list_filter = ("department", "degree_level", "is_active")
    search_fields = ("name", "code")


@admin.register(Semester)
class SemesterAdmin(admin.ModelAdmin):
    list_display = ("academic_program", "number", "label", "is_active")
    list_filter = ("academic_program", "is_active")


@admin.register(Faculty)
class FacultyAdmin(admin.ModelAdmin):
    list_display = ("name", "department", "designation", "is_active")
    list_filter = ("department", "is_active")
    search_fields = ("name", "email")


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "is_catalogue", "owner", "offering", "updated_at")
    list_filter = ("is_catalogue", "university", "department")
    search_fields = ("name", "code")
    raw_id_fields = (
        "owner",
        "offering",
        "university",
        "department",
        "academic_program",
        "semester",
        "faculty",
    )


@admin.register(CourseOffering)
class CourseOfferingAdmin(admin.ModelAdmin):
    list_display = ("course", "semester", "academic_year", "section", "is_active")
    list_filter = ("semester", "is_active")
    raw_id_fields = ("course", "faculty")


@admin.register(CourseTopic)
class CourseTopicAdmin(admin.ModelAdmin):
    list_display = ("title", "course", "parent", "position")
    list_filter = ("course",)
    search_fields = ("title",)
    raw_id_fields = ("course", "parent")


@admin.register(TopicPrerequisite)
class TopicPrerequisiteAdmin(admin.ModelAdmin):
    list_display = ("topic", "prerequisite")
    raw_id_fields = ("topic", "prerequisite")


@admin.register(CrossCourseTopicLink)
class CrossCourseTopicLinkAdmin(admin.ModelAdmin):
    list_display = ("owner", "from_topic", "to_topic", "created_at")
    raw_id_fields = ("owner", "from_topic", "to_topic")


@admin.register(StudentCourse)
class StudentCourseAdmin(admin.ModelAdmin):
    list_display = ("user", "course", "is_pinned", "added_at")
    raw_id_fields = ("user", "course")


@admin.register(TopicProgress)
class TopicProgressAdmin(admin.ModelAdmin):
    list_display = ("user", "topic", "status", "confidence", "updated_by", "updated_at")
    list_filter = ("status", "updated_by")
    raw_id_fields = ("user", "topic")


@admin.register(TopicProgressEvent)
class TopicProgressEventAdmin(admin.ModelAdmin):
    list_display = ("user", "topic", "from_status", "to_status", "actor", "created_at")
    list_filter = ("actor", "to_status")
    raw_id_fields = ("user", "topic")
    readonly_fields = ("user", "topic", "from_status", "to_status", "actor", "note", "created_at")
