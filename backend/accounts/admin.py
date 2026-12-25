from django.contrib import admin

from .models import AcademicAffiliation, StudentProfile, User


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ("email", "username", "role", "is_active", "date_joined")
    list_filter = ("role", "is_active", "is_staff")
    search_fields = ("email", "username")
    ordering = ("-date_joined",)


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "university", "department", "preferred_language", "updated_at")
    search_fields = ("user__email", "university", "department")


@admin.register(AcademicAffiliation)
class AcademicAffiliationAdmin(admin.ModelAdmin):
    list_display = ("user", "university", "department", "is_primary")
    list_filter = ("is_primary",)
    search_fields = ("user__email", "university", "department")
