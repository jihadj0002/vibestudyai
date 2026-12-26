"""Helpers for message trees, branch resolution, titles and LLM context."""

from __future__ import annotations

from .models import Conversation, ExplanationStyle, Message, MessageRole, MessageStatus

SYSTEM_PROMPT = (
    "You are VibeStudyAI, a patient academic tutor. Explain concepts clearly, "
    "show the steps of mathematical derivations, and use Markdown with LaTeX "
    "($...$ inline, $$...$$ display) for mathematics."
)

EXPLANATION_STYLE_PROMPTS = {
    ExplanationStyle.SIMPLE.value: (
        "Explain in simple, accessible language, avoiding unnecessary jargon and defining "
        "key terms briefly."
    ),
    ExplanationStyle.DETAILED.value: (
        "Give a thorough, detailed explanation with definitions, context, and fully worked "
        "reasoning."
    ),
    ExplanationStyle.FACULTY.value: (
        "Explain like a university faculty member: precise terminology, formal structure, "
        "justified steps, and relevant academic context."
    ),
    ExplanationStyle.DERIVATION.value: (
        "Derive every mathematical result step by step, stating assumptions and justifying "
        "each transformation."
    ),
    ExplanationStyle.EXAM.value: (
        "Answer in an exam-focused format: key points, common pitfalls, and a concise model answer."
    ),
    ExplanationStyle.REVISION_NOTES.value: (
        "Organize the answer as concise revision notes with short headings and bullet points."
    ),
    ExplanationStyle.ANALOGIES.value: (
        "Use concrete examples and analogies to make the idea intuitive, then connect them "
        "back to the formal concept."
    ),
}

TITLE_MAX_LENGTH = 60
PREVIEW_MAX_LENGTH = 120


def collapse_text(text: str) -> str:
    return " ".join((text or "").split())


def auto_title(text: str, max_length: int = TITLE_MAX_LENGTH) -> str:
    """Derive a short conversation title from the first user message."""
    one_line = collapse_text(text)
    if not one_line:
        return ""
    if len(one_line) <= max_length:
        return one_line
    return one_line[: max_length - 1].rstrip() + "…"


def preview_text(text: str, max_length: int = PREVIEW_MAX_LENGTH) -> str:
    one_line = collapse_text(text)
    if len(one_line) <= max_length:
        return one_line
    return one_line[: max_length - 1].rstrip() + "…"


def path_messages(leaf: Message | None) -> list[Message]:
    """Return the root-to-leaf path for a node, guarding against cycles."""
    chain: list[Message] = []
    seen: set[int] = set()
    node = leaf
    while node is not None:
        if node.pk in seen:
            break
        seen.add(node.pk)
        chain.append(node)
        node = node.parent
    chain.reverse()
    return chain


def deepest_leaf(message: Message | None) -> Message | None:
    """Pick the most recently created descendant branch from a node."""
    node = message
    seen: set[int] = set()
    while node is not None and node.pk not in seen:
        seen.add(node.pk)
        children = list(node.children.all())
        if not children:
            break
        node = max(children, key=lambda child: (child.created_at, child.pk))
    return node


def resolve_leaf(conversation: Conversation, leaf_id: int | None = None) -> Message | None:
    """Resolve the branch leaf for a conversation.

    With ``leaf_id`` the node must belong to the conversation. Without it we
    use ``current_leaf`` (or the newest message) and descend to its latest leaf.
    """
    if leaf_id is not None:
        node = Message.objects.filter(conversation_id=conversation.pk, pk=leaf_id).first()
        if node is None:
            raise Message.DoesNotExist(f"Message {leaf_id} is not in this conversation.")
        return deepest_leaf(node)
    if conversation.current_leaf_id:
        node = Message.objects.filter(
            conversation_id=conversation.pk, pk=conversation.current_leaf_id
        ).first()
        if node is not None:
            return deepest_leaf(node)
    latest = (
        Message.objects.filter(conversation_id=conversation.pk).order_by("created_at", "id").last()
    )
    return deepest_leaf(latest) if latest is not None else None


def message_siblings(message: Message) -> list[Message]:
    """All versions sharing the same parent and role (branch switcher data)."""
    return list(
        Message.objects.filter(
            conversation_id=message.conversation_id,
            parent_id=message.parent_id,
            role=message.role,
        ).order_by("created_at", "id")
    )


def resolve_explanation_style(conversation: Conversation) -> str:
    style = (conversation.explanation_style or "").strip()
    if style in EXPLANATION_STYLE_PROMPTS:
        return style
    if conversation.owner_id:
        from accounts.models import StudentProfile

        preferred = (
            StudentProfile.objects.filter(user_id=conversation.owner_id)
            .values_list("preferred_explanation_style", flat=True)
            .first()
        )
        if preferred in EXPLANATION_STYLE_PROMPTS:
            return preferred
    return ""


def build_llm_messages(conversation: Conversation, parent: Message | None) -> list[dict[str, str]]:
    """Assemble the chat history for the active branch up to ``parent``."""
    system_parts = [SYSTEM_PROMPT]
    if conversation.course_id:
        course = conversation.course
        system_parts.append(f"Active course: {course.name} ({course.code or 'no code'}).")
    if conversation.topic_id:
        topic = conversation.topic
        system_parts.append(f"Active topic: {topic.title}.")
    style = resolve_explanation_style(conversation)
    if style:
        system_parts.append(f"Explanation style: {EXPLANATION_STYLE_PROMPTS[style]}")
    messages: list[dict[str, str]] = [{"role": "system", "content": " ".join(system_parts)}]
    for item in path_messages(parent):
        if item.role not in {MessageRole.USER, MessageRole.ASSISTANT}:
            continue
        if not (item.content or "").strip():
            continue
        if item.status in {MessageStatus.ERROR, MessageStatus.PENDING, MessageStatus.STREAMING}:
            continue
        messages.append({"role": item.role, "content": item.content})
    return messages
