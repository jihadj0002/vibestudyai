import { ArrowLeft, Copy, Pencil, Plus, Trash2 } from "lucide-react";
import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, Navigate, useNavigate, useParams } from "react-router-dom";

import { TopicTree } from "@/components/academic/TopicTree";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useI18n } from "@/i18n";
import { buildTopicTree } from "@/lib/academic";
import {
  createTopic,
  deleteCourse,
  deleteTopic,
  duplicateCourse,
  fetchCourse,
  setTopicProgress,
  updateCourse,
  updateTopic,
  type CourseDetailData,
  type TopicStatusKey,
} from "@/lib/api";
import { useAuth } from "@/lib/auth";

export function CourseDetailPage() {
  const { t } = useI18n();
  const { user, loading: authLoading } = useAuth();
  const navigate = useNavigate();
  const params = useParams();
  const courseId = Number(params.id);
  const validId = Number.isInteger(courseId) && courseId > 0;

  const [course, setCourse] = useState<CourseDetailData | null>(null);
  const [loaded, setLoaded] = useState(false);
  const [error, setError] = useState("");
  const [editing, setEditing] = useState(false);
  const [editName, setEditName] = useState("");
  const [editCode, setEditCode] = useState("");
  const [editDescription, setEditDescription] = useState("");
  const [saving, setSaving] = useState(false);
  const [duplicating, setDuplicating] = useState(false);
  const [addingRoot, setAddingRoot] = useState(false);
  const [rootTitle, setRootTitle] = useState("");
  const [addingRootBusy, setAddingRootBusy] = useState(false);

  const load = useCallback(async () => {
    if (!validId) {
      setLoaded(true);
      return;
    }
    try {
      const data = await fetchCourse(courseId);
      setCourse(data);
      setError("");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to load course");
    } finally {
      setLoaded(true);
    }
  }, [courseId, validId]);

  useEffect(() => {
    if (!user) return;
    void load();
  }, [user, load]);

  const tree = useMemo(() => (course ? buildTopicTree(course.topics) : []), [course]);

  if (authLoading) {
    return (
      <div className="flex items-center justify-center py-20">
        <p className="text-muted-foreground">{t.courses.loading}</p>
      </div>
    );
  }
  if (!user) return <Navigate to="/login" replace />;

  const refresh = async () => {
    const data = await fetchCourse(courseId);
    setCourse(data);
  };

  const run = async (action: () => Promise<void>) => {
    setError("");
    try {
      await action();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Request failed");
      throw err;
    }
  };

  const handleStatusChange = (topicId: number, status: TopicStatusKey) =>
    run(async () => {
      await setTopicProgress(topicId, { status });
      await refresh();
    });

  const handleAddChild = (parentId: number, title: string) =>
    run(async () => {
      await createTopic(courseId, { title, parent: parentId });
      await refresh();
    });

  const handleRename = (topicId: number, title: string) =>
    run(async () => {
      await updateTopic(topicId, { title });
      await refresh();
    });

  const handleDeleteTopic = (topicId: number) =>
    run(async () => {
      await deleteTopic(topicId);
      await refresh();
    });

  const handleAddRoot = async (event: React.FormEvent) => {
    event.preventDefault();
    const title = rootTitle.trim();
    if (!title) return;
    setAddingRootBusy(true);
    try {
      await run(async () => {
        await createTopic(courseId, { title });
        await refresh();
      });
      setRootTitle("");
      setAddingRoot(false);
    } catch {
      // reported through error state
    } finally {
      setAddingRootBusy(false);
    }
  };

  const startEdit = () => {
    if (!course) return;
    setEditName(course.name);
    setEditCode(course.code);
    setEditDescription(course.description);
    setEditing(true);
  };

  const handleSaveEdit = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!course || !editName.trim()) return;
    setSaving(true);
    try {
      await run(async () => {
        const updated = await updateCourse(course.id, {
          name: editName.trim(),
          code: editCode.trim(),
          description: editDescription.trim(),
        });
        setCourse((previous) => (previous ? { ...previous, ...updated } : previous));
      });
      setEditing(false);
    } catch {
      // reported through error state
    } finally {
      setSaving(false);
    }
  };

  const handleDuplicate = async () => {
    if (!course) return;
    setDuplicating(true);
    setError("");
    try {
      const copy = await duplicateCourse(course.id);
      navigate(`/courses/${copy.id}`);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to duplicate course");
      setDuplicating(false);
    }
  };

  const handleDeleteCourse = async () => {
    if (!course) return;
    if (!window.confirm(t.courses.confirmDeleteCourse)) return;
    setError("");
    try {
      await deleteCourse(course.id);
      navigate("/courses");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to delete course");
    }
  };

  if (!loaded && !error) {
    return <p className="py-10 text-center text-sm text-muted-foreground">{t.courses.loading}</p>;
  }

  if (!course) {
    return (
      <div className="mx-auto max-w-xl space-y-4 py-10 text-center">
        <h1 className="text-xl font-semibold">{t.courses.notFound}</h1>
        {error && <p className="text-sm text-destructive">{error}</p>}
        <Button variant="outline" onClick={() => navigate("/courses")}>
          {t.courses.back}
        </Button>
      </div>
    );
  }

  const isOwner = course.owner === user.id;
  const progress = course.progress;

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <Link
        to="/courses"
        className="inline-flex items-center gap-1.5 text-sm text-muted-foreground hover:text-foreground"
      >
        <ArrowLeft className="h-4 w-4" />
        {t.courses.back}
      </Link>

      {error && (
        <p className="rounded-md border border-destructive/30 bg-destructive/10 px-3 py-2 text-sm text-destructive">
          {error}
        </p>
      )}

      <div className="space-y-2">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="text-2xl font-semibold tracking-tight">{course.name}</h1>
              <span className="rounded-full bg-muted px-2 py-0.5 text-[10px] font-medium text-muted-foreground">
                {course.is_catalogue ? t.courses.catalogueBadge : t.courses.personal}
              </span>
            </div>
            {course.code && <p className="text-sm text-muted-foreground">{course.code}</p>}
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              disabled={duplicating}
              onClick={() => void handleDuplicate()}
            >
              <Copy className="mr-1.5 h-3.5 w-3.5" />
              {duplicating ? t.courses.duplicating : t.courses.duplicate}
            </Button>
            {isOwner && !editing && (
              <Button variant="outline" size="sm" onClick={startEdit}>
                <Pencil className="mr-1.5 h-3.5 w-3.5" />
                {t.courses.edit}
              </Button>
            )}
            {isOwner && (
              <Button
                variant="outline"
                size="sm"
                className="text-destructive"
                onClick={() => void handleDeleteCourse()}
              >
                <Trash2 className="mr-1.5 h-3.5 w-3.5" />
                {t.courses.delete}
              </Button>
            )}
          </div>
        </div>
        {!editing && course.description && (
          <p className="text-sm text-muted-foreground">{course.description}</p>
        )}
      </div>

      {editing && (
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base">{t.courses.edit}</CardTitle>
          </CardHeader>
          <CardContent>
            <form className="grid gap-3 sm:grid-cols-2" onSubmit={handleSaveEdit}>
              <div className="space-y-1.5">
                <Label htmlFor="edit-name">{t.courses.courseName}</Label>
                <Input
                  id="edit-name"
                  value={editName}
                  onChange={(event) => setEditName(event.target.value)}
                  required
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="edit-code">{t.courses.courseCode}</Label>
                <Input
                  id="edit-code"
                  value={editCode}
                  onChange={(event) => setEditCode(event.target.value)}
                />
              </div>
              <div className="space-y-1.5 sm:col-span-2">
                <Label htmlFor="edit-description">{t.courses.description}</Label>
                <Input
                  id="edit-description"
                  value={editDescription}
                  onChange={(event) => setEditDescription(event.target.value)}
                />
              </div>
              <div className="flex gap-2 sm:col-span-2">
                <Button type="submit" disabled={saving || !editName.trim()}>
                  {saving ? t.courses.loading : t.courses.save}
                </Button>
                <Button type="button" variant="ghost" onClick={() => setEditing(false)}>
                  {t.courses.cancel}
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>
      )}

      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="text-base">{t.courses.progress}</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          <div className="h-2 w-full overflow-hidden rounded-full bg-muted">
            <div
              className="h-full rounded-full bg-primary transition-all"
              style={{ width: `${progress.percent}%` }}
            />
          </div>
          <div className="grid grid-cols-3 gap-2 text-center text-sm">
            <div>
              <p className="text-lg font-semibold">
                {progress.studied}/{progress.total}
              </p>
              <p className="text-xs text-muted-foreground">{t.courses.studied}</p>
            </div>
            <div>
              <p className="text-lg font-semibold">{progress.completed}</p>
              <p className="text-xs text-muted-foreground">{t.courses.completed}</p>
            </div>
            <div>
              <p className="text-lg font-semibold">{progress.percent}%</p>
              <p className="text-xs text-muted-foreground">{t.courses.progress}</p>
            </div>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="text-base">{t.courses.materials}</CardTitle>
          <CardDescription>{t.courses.materialsHint}</CardDescription>
        </CardHeader>
      </Card>

      <section className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-lg font-semibold">
            {t.courses.topics} ({course.topic_count})
          </h2>
          {isOwner && (
            <Button
              size="sm"
              variant={addingRoot ? "outline" : "default"}
              onClick={() => setAddingRoot((value) => !value)}
            >
              <Plus className="mr-1.5 h-3.5 w-3.5" />
              {t.courses.addTopic}
            </Button>
          )}
        </div>

        {addingRoot && isOwner && (
          <form className="flex flex-wrap items-center gap-2" onSubmit={handleAddRoot}>
            <Input
              value={rootTitle}
              onChange={(event) => setRootTitle(event.target.value)}
              placeholder={t.courses.topicTitle}
              className="max-w-xs"
              autoFocus
            />
            <Button type="submit" size="sm" disabled={addingRootBusy || !rootTitle.trim()}>
              {t.courses.add}
            </Button>
            <Button
              type="button"
              size="sm"
              variant="ghost"
              onClick={() => {
                setAddingRoot(false);
                setRootTitle("");
              }}
            >
              {t.courses.cancel}
            </Button>
          </form>
        )}

        {tree.length === 0 ? (
          <Card>
            <CardContent className="py-6 text-center text-sm text-muted-foreground">
              {t.courses.noTopics}
            </CardContent>
          </Card>
        ) : (
          <TopicTree
            nodes={tree}
            editable={isOwner}
            onStatusChange={handleStatusChange}
            onAddChild={handleAddChild}
            onRename={handleRename}
            onDelete={handleDeleteTopic}
          />
        )}
      </section>
    </div>
  );
}
