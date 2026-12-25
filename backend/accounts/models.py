from django.contrib.auth.models import AbstractUser
from django.db import models


class Role(models.TextChoices):
    STUDENT = "student", "Student"
    CONTRIBUTOR = "contributor", "Contributor"
    MODERATOR = "moderator", "Moderator"
    ADMIN = "admin", "Admin"


def default_profile_data():
    return {}


class User(AbstractUser):
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.STUDENT)
    email = models.EmailField(unique=True, blank=False, null=False)
    email_verified = models.BooleanField(default=False)

    REQUIRED_FIELDS = ["email"]

    class Meta:
        db_table = "accounts_user"

    def __str__(self):
        return self.email


class StudentProfile(models.Model):
    LANGUAGE_CHOICES = (("en", "English"), ("bn", "Bengali"))
    STYLE_CHOICES = (
        ("simple", "Simple"),
        ("detailed", "Detailed"),
        ("derivation", "Mathematical Derivation"),
        ("exam", "Exam-Oriented"),
        ("analogies", "Examples and Analogies"),
    )

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    bio = models.TextField(blank=True, default="")
    country = models.CharField(max_length=100, blank=True, default="")
    university = models.CharField(max_length=255, blank=True, default="")
    department = models.CharField(max_length=255, blank=True, default="")
    academic_program = models.CharField(max_length=255, blank=True, default="")
    semester = models.CharField(max_length=50, blank=True, default="")
    academic_year = models.CharField(max_length=50, blank=True, default="")
    preferred_language = models.CharField(max_length=10, choices=LANGUAGE_CHOICES, default="en")
    preferred_explanation_style = models.CharField(
        max_length=20, choices=STYLE_CHOICES, blank=True, default=""
    )
    learning_objectives = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "accounts_profile"

    def __str__(self):
        return f"Profile({self.user.email})"

    def completeness(self) -> dict:
        fields = {
            "bio": self.bio,
            "country": self.country,
            "university": self.university,
            "department": self.department,
            "academic_program": self.academic_program,
            "semester": self.semester,
            "academic_year": self.academic_year,
            "preferred_explanation_style": self.preferred_explanation_style,
        }
        filled = sum(1 for v in fields.values() if v.strip())
        missing = [k for k, v in fields.items() if not v.strip()]
        return {
            "total": len(fields),
            "filled": filled,
            "missing": missing,
            "percent": round(filled / len(fields) * 100) if fields else 0,
        }


class AcademicAffiliation(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="affiliations")
    university = models.CharField(max_length=255, blank=True, default="")
    department = models.CharField(max_length=255, blank=True, default="")
    academic_program = models.CharField(max_length=255, blank=True, default="")
    semester = models.CharField(max_length=50, blank=True, default="")
    academic_year = models.CharField(max_length=50, blank=True, default="")
    is_primary = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "accounts_affiliation"
        verbose_name = "academic affiliation"
        verbose_name_plural = "academic affiliations"

    def __str__(self):
        parts = [self.university, self.department, self.academic_program]
        return " - ".join(p for p in parts if p) or f"Affiliation #{self.pk}"
