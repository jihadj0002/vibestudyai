from django.contrib import admin

from .models import Conversation, Message


class MessageInline(admin.TabularInline):
    model = Message
    extra = 0
    fields = ("role", "content", "parent", "status", "created_at")
    readonly_fields = ("role", "content", "parent", "status", "created_at")
    can_delete = False
    show_change_link = True


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "owner", "power", "course", "last_message_at", "updated_at")
    list_filter = ("power",)
    search_fields = ("title", "owner__email")
    list_select_related = ("owner", "course")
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
