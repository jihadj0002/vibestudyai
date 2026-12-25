"""Shared model primitives: ownership-scoped querysets and abstract bases."""

from django.conf import settings
from django.db import models


class OwnershipQuerySet(models.QuerySet):
    """Queryset whose rows belong to one user.

    Subclasses may point ``owner_field`` at a related path (for example
    ``course__owner``) so child records inherit the same scoping rule.
    """

    owner_field = "owner"

    def for_user(self, user):
        if not getattr(user, "is_authenticated", False):
            return self.none()
        return self.filter(**{self.owner_field: user})


class OwnedModel(models.Model):
    """Abstract base for rows owned by a single student."""

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="%(app_label)s_%(class)s_owned",
    )
    objects = OwnershipQuerySet.as_manager()

    class Meta:
        abstract = True
