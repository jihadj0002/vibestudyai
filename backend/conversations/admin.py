from django.contrib import admin

from .models import (
    Collection,
    CollectionItem,
    Conversation,
    ConversationFolder,
    Message,
    MessageBookmark,
    MessageFeedback,
    Note,
)


class MessageInline(admin.TabularInline):
    model = Message
    extra = 0
    fields = ("role", "content", "parent", "status", "created_at")
    readonly_fields = ("role", "content", "parent", "status", "created_at")
    can_delete = False
    show_change_link = True


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "title",
        "owner",
        "power",
        "course",
        "folder",
        "explanation_style",
        "last_message_at",
        "updated_at",
    )
    list_filter = ("power", "explanation_style")
    search_fields = ("title", "owner__email")
    list_select_related = ("owner", "course", "folder")
    readonly_fields = ("owner", "current_leaf", "last_message_at", "created_at", "updated_at")
    inlines = (MessageInline,)


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "conversation",
        "role",
        "status",
        "short_content",
        "provider",
        "created_at",
    )
    list_filter = ("role", "status", "provider")
    search_fields = ("content", "conversation__title", "conversation__owner__email")
    list_select_related = ("conversation", "model")
    readonly_fields = (
        "conversation",
        "parent",
        "role",
        "content",
        "status",
        "model",
        "provider",
        "prompt_tokens",
        "completion_tokens",
        "cost_usd",
        "credits",
        "ai_request",
        "error",
        "created_at",
        "updated_at",
    )

    @admin.display(description="Content")
    def short_content(self, obj):
        preview = " ".join((obj.content or "").split())
        return preview[:60] + ("…" if len(preview) > 60 else "")


@admin.register(ConversationFolder)
class ConversationFolderAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "owner", "position", "created_at")
    search_fields = ("name", "owner__email")
    list_select_related = ("owner",)


@admin.register(Collection)
class CollectionAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "user", "created_at", "updated_at")
    search_fields = ("name", "user__email")
    list_select_related = ("user",)


@admin.register(CollectionItem)
class CollectionItemAdmin(admin.ModelAdmin):
    list_display = ("id", "collection", "message", "created_at")
    list_select_related = ("collection", "message")


@admin.register(Note)
class NoteAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "user", "message", "collection", "created_at")
    search_fields = ("title", "content", "user__email")
    list_select_related = ("user", "message", "collection")


@admin.register(MessageBookmark)
class MessageBookmarkAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "message", "created_at")
    list_select_related = ("user", "message")


@admin.register(MessageFeedback)
class MessageFeedbackAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "message", "rating", "reported_at", "updated_at")
    list_filter = ("rating",)
    list_select_related = ("user", "message")
