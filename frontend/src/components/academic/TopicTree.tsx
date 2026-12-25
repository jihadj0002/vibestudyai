import { Check, ChevronDown, ChevronRight, Pencil, Plus, Trash2, X } from "lucide-react";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useI18n } from "@/i18n";
import { TOPIC_STATUSES, flattenTopicTree, type TopicNode } from "@/lib/academic";
import type { TopicStatusKey } from "@/lib/api";
import { cn } from "@/lib/utils";

interface TopicActions {
  editable: boolean;
  onStatusChange: (topicId: number, status: TopicStatusKey) => Promise<void>;
  onAddChild: (parentId: number, title: string) => Promise<void>;
  onRename: (topicId: number, title: string) => Promise<void>;
  onDelete: (topicId: number) => Promise<void>;
}

interface TopicTreeProps extends TopicActions {
  nodes: TopicNode[];
}

interface TopicItemProps extends TopicActions {
  node: TopicNode;
  titleById: Map<number, string>;
}

const STATUS_TEXT: Record<TopicStatusKey, string> = {
  not_started: "text-muted-foreground",
  learning: "text-blue-600 dark:text-blue-400",
  practicing: "text-amber-600 dark:text-amber-400",
  needs_revision: "text-rose-600 dark:text-rose-400",
  understood: "text-emerald-600 dark:text-emerald-400",
  completed: "text-primary",
};

function TopicItem({
  node,
  editable,
  titleById,
  onStatusChange,
  onAddChild,
  onRename,
  onDelete,
}: TopicItemProps) {
  const { t } = useI18n();
  const [expanded, setExpanded] = useState(true);
  const [adding, setAdding] = useState(false);
  const [newTitle, setNewTitle] = useState("");
  const [renaming, setRenaming] = useState(false);
  const [renameTitle, setRenameTitle] = useState(node.title);
  const [busy, setBusy] = useState(false);

  const hasChildren = node.children.length > 0;

  const run = async (action: () => Promise<void>) => {
    setBusy(true);
    try {
      await action();
      return true;
    } catch {
      return false;
    } finally {
      setBusy(false);
    }
  };

  const submitAdd = async (event: React.FormEvent) => {
    event.preventDefault();
    const title = newTitle.trim();
    if (!title) return;
    const ok = await run(() => onAddChild(node.id, title));
    if (ok) {
      setNewTitle("");
      setAdding(false);
      setExpanded(true);
    }
  };

  const submitRename = async (event: React.FormEvent) => {
    event.preventDefault();
    const title = renameTitle.trim();
    if (!title) return;
    const ok = await run(() => onRename(node.id, title));
    if (ok) setRenaming(false);
  };

  return (
    <li>
      <div className="flex flex-wrap items-center gap-1.5 rounded-md border border-border bg-card px-2 py-1.5">
        {hasChildren ? (
          <button
            type="button"
            className="text-muted-foreground hover:text-foreground"
            onClick={() => setExpanded((value) => !value)}
            aria-label="Toggle subtopics"
          >
            {expanded ? (
              <ChevronDown className="h-4 w-4" />
            ) : (
              <ChevronRight className="h-4 w-4" />
            )}
          </button>
        ) : (
          <span className="inline-block h-4 w-4" />
        )}

        {renaming ? (
          <form className="flex min-w-0 flex-1 items-center gap-1" onSubmit={submitRename}>
            <Input
              value={renameTitle}
              onChange={(event) => setRenameTitle(event.target.value)}
              className="h-8 max-w-xs"
              autoFocus
            />
            <Button type="submit" size="icon" variant="ghost" disabled={busy} aria-label={t.courses.save}>
              <Check className="h-3.5 w-3.5" />
            </Button>
            <Button
              type="button"
              size="icon"
              variant="ghost"
              disabled={busy}
              onClick={() => {
                setRenaming(false);
                setRenameTitle(node.title);
              }}
              aria-label={t.courses.cancel}
            >
              <X className="h-3.5 w-3.5" />
            </Button>
          </form>
        ) : (
          <span className="min-w-0 flex-1 text-sm font-medium">{node.title}</span>
        )}

        <select
          value={node.status}
          disabled={busy}
          onChange={(event) => {
            const status = event.target.value as TopicStatusKey;
            void run(() => onStatusChange(node.id, status));
          }}
          aria-label={t.courses.progress}
          className={cn(
            "h-7 rounded-md border border-input bg-background px-1.5 text-xs",
            STATUS_TEXT[node.status],
          )}
        >
          {TOPIC_STATUSES.map((status) => (
            <option key={status} value={status}>
              {t.courses.statuses[status]}
            </option>
          ))}
        </select>

        {editable && !renaming && (
          <>
            <Button
              type="button"
              variant="ghost"
              size="icon"
              className="h-7 w-7"
              onClick={() => setAdding((value) => !value)}
              aria-label={t.courses.addSubtopic}
            >
              <Plus className="h-3.5 w-3.5" />
            </Button>
            <Button
              type="button"
              variant="ghost"
              size="icon"
              className="h-7 w-7"
              onClick={() => {
                setRenameTitle(node.title);
                setRenaming(true);
              }}
              aria-label={t.courses.rename}
            >
              <Pencil className="h-3.5 w-3.5" />
            </Button>
            <Button
              type="button"
              variant="ghost"
              size="icon"
              className="h-7 w-7 text-destructive"
              disabled={busy}
              onClick={() => {
                if (window.confirm(t.courses.confirmDeleteTopic)) {
                  void run(() => onDelete(node.id));
                }
              }}
              aria-label={t.courses.delete}
            >
              <Trash2 className="h-3.5 w-3.5" />
            </Button>
          </>
        )}
      </div>

      {node.prerequisites.length > 0 && (
        <p className="mt-0.5 pl-8 text-[11px] text-muted-foreground">
          Requires:{" "}
          {node.prerequisites.map((id) => titleById.get(id) ?? `#${id}`).join(", ")}
        </p>
      )}

      {adding && editable && (
        <form className="mt-1.5 flex items-center gap-1.5 pl-8" onSubmit={submitAdd}>
          <Input
            value={newTitle}
            onChange={(event) => setNewTitle(event.target.value)}
            placeholder={t.courses.topicTitle}
            className="h-8 max-w-xs"
            autoFocus
          />
          <Button type="submit" size="sm" disabled={busy}>
            {t.courses.add}
          </Button>
          <Button type="button" size="sm" variant="ghost" onClick={() => setAdding(false)}>
            {t.courses.cancel}
          </Button>
        </form>
      )}

      {hasChildren && expanded && (
        <ul className="ml-4 mt-1.5 space-y-1 border-l border-border pl-3">
          {node.children.map((child) => (
            <TopicItem
              key={child.id}
              node={child}
              editable={editable}
              titleById={titleById}
              onStatusChange={onStatusChange}
              onAddChild={onAddChild}
              onRename={onRename}
              onDelete={onDelete}
            />
          ))}
        </ul>
      )}
    </li>
  );
}

export function TopicTree(props: TopicTreeProps) {
  const { nodes, ...rest } = props;
  const titleById = new Map(flattenTopicTree(nodes).map((node) => [node.id, node.title]));
  if (nodes.length === 0) return null;
  return (
    <ul className="space-y-1.5">
      {nodes.map((node) => (
        <TopicItem key={node.id} node={node} titleById={titleById} {...rest} />
      ))}
    </ul>
  );
}
