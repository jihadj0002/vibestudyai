import { ArrowLeft, Bookmark, FolderOpen, Plus, Trash2 } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { Link, Navigate } from "react-router-dom";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useI18n } from "@/i18n";
import {
  createCollection,
  deleteCollection,
  deleteNote,
  fetchCollection,
  fetchCollections,
  fetchNotes,
  updateNote,
  type CollectionData,
  type CollectionDetailData,
  type NoteData,
} from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { formatDateTime } from "@/lib/billing";

export function LibraryPage() {
  const { t } = useI18n();
  const { user, loading: authLoading } = useAuth();
  const [collections, setCollections] = useState<CollectionData[]>([]);
  const [notes, setNotes] = useState<NoteData[]>([]);
  const [details, setDetails] = useState<Record<number, CollectionDetailData>>({});
  const [expanded, setExpanded] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [collectionName, setCollectionName] = useState("");
  const [collectionDescription, setCollectionDescription] = useState("");
  const [creating, setCreating] = useState(false);
  const [editingNote, setEditingNote] = useState<number | null>(null);
  const [noteDraft, setNoteDraft] = useState({ title: "", content: "", collection: "" });
  const [savingNote, setSavingNote] = useState(false);
  const [message, setMessage] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [collectionData, noteData] = await Promise.all([fetchCollections(), fetchNotes()]);
      setCollections(collectionData);
      setNotes(noteData);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : t.library.errorFallback);
    } finally {
      setLoading(false);
    }
  }, [t.library.errorFallback]);

  useEffect(() => {
    if (user) void load();
  }, [user, load]);

  if (authLoading || loading) {
    return (
      <div className="flex items-center justify-center py-20">
        <p className="text-sm text-muted-foreground">{t.library.loading}</p>
      </div>
    );
  }
  if (!user) return <Navigate to="/login" replace />;

  const reloadCollections = async () => {
    setCollections(await fetchCollections());
  };

  const handleCreateCollection = async () => {
    const name = collectionName.trim();
    if (!name || creating) return;
    setCreating(true);
    setError("");
    setMessage("");
    try {
      await createCollection({ name, description: collectionDescription.trim() });
      setCollectionName("");
      setCollectionDescription("");
      await reloadCollections();
      setMessage(t.library.saved);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : t.library.errorFallback);
    } finally {
      setCreating(false);
    }
  };

  const handleToggleCollection = async (id: number) => {
    if (expanded === id) {
      setExpanded(null);
      return;
    }
    setExpanded(id);
    if (!details[id]) {
      try {
        const detail = await fetchCollection(id);
        setDetails((prev) => ({ ...prev, [id]: detail }));
      } catch (err: unknown) {
        setError(err instanceof Error ? err.message : t.library.errorFallback);
      }
    }
  };

  const handleDeleteCollection = async (collection: CollectionData) => {
    if (!window.confirm(`${t.library.deleteCollectionConfirm} (${collection.name})`)) return;
    setError("");
    try {
      await deleteCollection(collection.id);
      if (expanded === collection.id) setExpanded(null);
      await Promise.all([reloadCollections(), fetchNotes().then(setNotes)]);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : t.library.errorFallback);
    }
  };

  const beginEditNote = (note: NoteData) => {
    setEditingNote(note.id);
    setNoteDraft({
      title: note.title,
      content: note.content,
      collection: note.collection ? String(note.collection) : "",
    });
  };

  const saveNote = async (note: NoteData) => {
    if (savingNote) return;
    setSavingNote(true);
    setError("");
    try {
      const updated = await updateNote(note.id, {
        title: noteDraft.title,
        content: noteDraft.content,
        collection: noteDraft.collection ? Number(noteDraft.collection) : null,
      });
      setNotes((prev) => prev.map((item) => (item.id === note.id ? updated : item)));
      setEditingNote(null);
      setDetails({});
      await reloadCollections();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : t.library.errorFallback);
    } finally {
      setSavingNote(false);
    }
  };

  const handleDeleteNote = async (note: NoteData) => {
    if (!window.confirm(t.library.deleteNoteConfirm)) return;
    setError("");
    try {
      await deleteNote(note.id);
      setNotes((prev) => prev.filter((item) => item.id !== note.id));
      await reloadCollections();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : t.library.errorFallback);
    }
  };

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="space-y-1">
          <h1 className="text-2xl font-semibold tracking-tight md:text-3xl">{t.library.title}</h1>
          <p className="text-sm text-muted-foreground md:text-base">{t.library.subtitle}</p>
        </div>
        <Link to="/chat">
          <Button variant="outline" size="sm">
            <ArrowLeft className="h-3.5 w-3.5" />
            {t.library.backToChat}
          </Button>
        </Link>
      </div>

      {(error || message) && (
        <p
          className={
            error
              ? "rounded-md border border-destructive/30 bg-destructive/10 px-3 py-2 text-sm text-destructive"
              : "rounded-md border border-primary/30 bg-primary/5 px-3 py-2 text-sm text-primary"
          }
        >
          {error || message}
        </p>
      )}

      <div className="grid gap-6 lg:grid-cols-[1fr_1.2fr]">
        <section className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>{t.library.newCollection}</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="space-y-1.5">
                <Label htmlFor="collection-name">{t.library.collectionName}</Label>
                <Input
                  id="collection-name"
                  value={collectionName}
                  onChange={(event) => setCollectionName(event.target.value)}
                  placeholder={t.library.collectionName}
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="collection-description">{t.library.description}</Label>
                <Input
                  id="collection-description"
                  value={collectionDescription}
                  onChange={(event) => setCollectionDescription(event.target.value)}
                />
              </div>
              <Button
                onClick={() => void handleCreateCollection()}
                disabled={!collectionName.trim() || creating}
              >
                <Plus className="h-3.5 w-3.5" />
                {creating ? t.library.creating : t.library.create}
              </Button>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>{t.library.collections}</CardTitle>
              <CardDescription>{t.library.itemsLabel.replace("{count}", String(collections.length))}</CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              {collections.length === 0 ? (
                <p className="text-sm text-muted-foreground">{t.library.emptyCollections}</p>
              ) : (
                collections.map((collection) => {
                  const detail = details[collection.id];
                  const open = expanded === collection.id;
                  return (
                    <div key={collection.id} className="rounded-md border border-border p-3">
                      <div className="flex items-start justify-between gap-2">
                        <button
                          type="button"
                          className="min-w-0 flex-1 text-left"
                          onClick={() => void handleToggleCollection(collection.id)}
                        >
                          <p className="truncate text-sm font-medium">{collection.name}</p>
                          {collection.description && (
                            <p className="mt-0.5 text-xs text-muted-foreground">{collection.description}</p>
                          )}
                          <p className="mt-1 text-[11px] text-muted-foreground">
                            {t.library.itemsLabel.replace("{count}", String(collection.item_count))}
                          </p>
                        </button>
                        <div className="flex shrink-0 items-center gap-1">
                          <Button
                            size="sm"
                            variant="ghost"
                            onClick={() => void handleToggleCollection(collection.id)}
                          >
                            <FolderOpen className="h-3.5 w-3.5" />
                            {t.library.items}
                          </Button>
                          <Button
                            size="icon"
                            variant="ghost"
                            aria-label={t.library.delete}
                            title={t.library.delete}
                            onClick={() => void handleDeleteCollection(collection)}
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </Button>
                        </div>
                      </div>
                      {open && (
                        <div className="mt-3 space-y-2 border-t border-border pt-3">
                          {!detail ? (
                            <p className="text-xs text-muted-foreground">{t.library.loading}</p>
                          ) : detail.items.length === 0 ? (
                            <p className="text-xs text-muted-foreground">{t.library.emptyCollections}</p>
                          ) : (
                            detail.items.map((item) => (
                              <div key={item.id} className="rounded bg-muted/50 p-2 text-xs">
                                <p className="text-[11px] font-medium capitalize text-muted-foreground">
                                  {item.message_role} · {formatDateTime(item.created_at)}
                                </p>
                                <p className="mt-1 whitespace-pre-wrap">{item.message_preview || "—"}</p>
                                <Link
                                  to={`/chat/${item.conversation}`}
                                  className="mt-1 inline-block text-primary hover:underline"
                                >
                                  {t.library.backToChat}
                                </Link>
                              </div>
                            ))
                          )}
                        </div>
                      )}
                    </div>
                  );
                })
              )}
            </CardContent>
          </Card>
        </section>

        <section>
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Bookmark className="h-4 w-4 text-primary" />
                {t.library.notes}
              </CardTitle>
              <CardDescription>{t.library.itemsLabel.replace("{count}", String(notes.length))}</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              {notes.length === 0 ? (
                <p className="text-sm text-muted-foreground">{t.library.emptyNotes}</p>
              ) : (
                notes.map((note) => {
                  const editing = editingNote === note.id;
                  return (
                    <div key={note.id} className="rounded-md border border-border p-3">
                      {editing ? (
                        <div className="space-y-3">
                          <div className="space-y-1.5">
                            <Label htmlFor={`note-title-${note.id}`}>{t.library.noteTitle}</Label>
                            <Input
                              id={`note-title-${note.id}`}
                              value={noteDraft.title}
                              onChange={(event) =>
                                setNoteDraft((prev) => ({ ...prev, title: event.target.value }))
                              }
                            />
                          </div>
                          <div className="space-y-1.5">
                            <Label htmlFor={`note-content-${note.id}`}>{t.library.noteContent}</Label>
                            <textarea
                              id={`note-content-${note.id}`}
                              rows={6}
                              value={noteDraft.content}
                              onChange={(event) =>
                                setNoteDraft((prev) => ({ ...prev, content: event.target.value }))
                              }
                              className="w-full resize-y rounded-md border border-input bg-background px-3 py-2 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                            />
                          </div>
                          <div className="space-y-1.5">
                            <Label htmlFor={`note-collection-${note.id}`}>{t.chat.chooseCollection}</Label>
                            <select
                              id={`note-collection-${note.id}`}
                              value={noteDraft.collection}
                              onChange={(event) =>
                                setNoteDraft((prev) => ({ ...prev, collection: event.target.value }))
                              }
                              className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                            >
                              <option value="">{t.library.noCollection}</option>
                              {collections.map((collection) => (
                                <option key={collection.id} value={collection.id}>
                                  {collection.name}
                                </option>
                              ))}
                            </select>
                          </div>
                          <div className="flex gap-2">
                            <Button
                              size="sm"
                              disabled={savingNote || !noteDraft.title.trim() || !noteDraft.content.trim()}
                              onClick={() => void saveNote(note)}
                            >
                              {t.library.save}
                            </Button>
                            <Button
                              size="sm"
                              variant="ghost"
                              onClick={() => setEditingNote(null)}
                              disabled={savingNote}
                            >
                              {t.library.cancel}
                            </Button>
                          </div>
                        </div>
                      ) : (
                        <>
                          <div className="flex items-start justify-between gap-2">
                            <div className="min-w-0">
                              <p className="text-sm font-medium">{note.title}</p>
                              <p className="mt-0.5 text-[11px] text-muted-foreground">
                                {formatDateTime(note.created_at)}
                                {note.collection
                                  ? ` · ${collections.find((c) => c.id === note.collection)?.name ?? t.library.collectionName}`
                                  : ""}
                              </p>
                            </div>
                            <div className="flex shrink-0 gap-1">
                              <Button size="sm" variant="outline" onClick={() => beginEditNote(note)}>
                                {t.library.edit}
                              </Button>
                              <Button
                                size="icon"
                                variant="ghost"
                                aria-label={t.library.delete}
                                title={t.library.delete}
                                onClick={() => void handleDeleteNote(note)}
                              >
                                <Trash2 className="h-3.5 w-3.5" />
                              </Button>
                            </div>
                          </div>
                          <p className="mt-2 whitespace-pre-wrap text-sm text-muted-foreground">
                            {note.content}
                          </p>
                          {note.message_preview && (
                            <p className="mt-2 rounded bg-muted/50 px-2 py-1 text-[11px] text-muted-foreground">
                              {note.message_preview}
                            </p>
                          )}
                        </>
                      )}
                    </div>
                  );
                })
              )}
            </CardContent>
          </Card>
        </section>
      </div>
    </div>
  );
}
