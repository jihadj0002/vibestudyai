import { useCallback, useEffect, useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useI18n } from "@/i18n";
import {
  createCourse,
  fetchCatalogue,
  fetchCourses,
  selectCatalogueCourse,
  unselectCatalogueCourse,
  type CourseData,
} from "@/lib/api";
import { useAuth } from "@/lib/auth";

function CourseCard({ course }: { course: CourseData }) {
  const { t } = useI18n();
  return (
    <Link to={`/courses/${course.id}`} className="group block">
      <Card className="h-full transition-colors hover:border-primary/50">
        <CardHeader className="space-y-1 pb-2">
          <div className="flex items-start justify-between gap-2">
            <CardTitle className="text-base group-hover:text-primary">{course.name}</CardTitle>
            <span className="shrink-0 rounded-full bg-muted px-2 py-0.5 text-[10px] font-medium text-muted-foreground">
              {course.is_catalogue ? t.courses.catalogueBadge : t.courses.personal}
            </span>
          </div>
          <CardDescription>
            {course.code || `${course.topic_count} ${t.courses.topics}`}
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-2">
          <div className="h-1.5 w-full overflow-hidden rounded-full bg-muted">
            <div
              className="h-full rounded-full bg-primary transition-all"
              style={{ width: `${course.progress.percent}%` }}
            />
          </div>
          <div className="flex items-center justify-between text-xs text-muted-foreground">
            <span>
              {course.progress.studied}/{course.progress.total} {t.courses.studied}
            </span>
            <span>{course.progress.percent}%</span>
          </div>
        </CardContent>
      </Card>
    </Link>
  );
}

export function CoursesPage() {
  const { t } = useI18n();
  const { user, loading: authLoading } = useAuth();
  const navigate = useNavigate();

  const [courses, setCourses] = useState<CourseData[] | null>(null);
  const [catalogue, setCatalogue] = useState<CourseData[] | null>(null);
  const [query, setQuery] = useState("");
  const [error, setError] = useState("");
  const [name, setName] = useState("");
  const [code, setCode] = useState("");
  const [description, setDescription] = useState("");
  const [creating, setCreating] = useState(false);
  const [busyId, setBusyId] = useState<number | null>(null);

  const loadCourses = useCallback(async () => {
    try {
      setCourses(await fetchCourses());
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to load courses");
    }
  }, []);

  useEffect(() => {
    if (!user) return;
    void loadCourses();
  }, [user, loadCourses]);

  useEffect(() => {
    if (!user) return;
    let active = true;
    const timer = window.setTimeout(() => {
      fetchCatalogue(query)
        .then((data) => {
          if (active) setCatalogue(data);
        })
        .catch((err: unknown) => {
          if (active) setError(err instanceof Error ? err.message : "Failed to load catalogue");
        });
    }, 200);
    return () => {
      active = false;
      window.clearTimeout(timer);
    };
  }, [user, query]);

  if (authLoading) {
    return (
      <div className="flex items-center justify-center py-20">
        <p className="text-muted-foreground">{t.courses.loading}</p>
      </div>
    );
  }
  if (!user) return <Navigate to="/login" replace />;

  const handleCreate = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!name.trim()) return;
    setCreating(true);
    setError("");
    try {
      const course = await createCourse({
        name: name.trim(),
        code: code.trim() || undefined,
        description: description.trim() || undefined,
      });
      navigate(`/courses/${course.id}`);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to create course");
      setCreating(false);
    }
  };

  const toggleSelect = async (course: CourseData) => {
    setBusyId(course.id);
    setError("");
    try {
      if (course.is_selected) {
        await unselectCatalogueCourse(course.id);
      } else {
        await selectCatalogueCourse(course.id);
      }
      const [my, cat] = await Promise.all([fetchCourses(), fetchCatalogue(query)]);
      setCourses(my);
      setCatalogue(cat);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to update selection");
    } finally {
      setBusyId(null);
    }
  };

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <div className="space-y-1">
        <h1 className="text-2xl font-semibold tracking-tight md:text-3xl">{t.courses.title}</h1>
        <p className="text-sm text-muted-foreground">{t.courses.subtitle}</p>
      </div>

      {error && (
        <p className="rounded-md border border-destructive/30 bg-destructive/10 px-3 py-2 text-sm text-destructive">
          {error}
        </p>
      )}

      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="text-base">{t.courses.createCourse}</CardTitle>
        </CardHeader>
        <CardContent>
          <form className="grid gap-3 sm:grid-cols-2" onSubmit={handleCreate}>
            <div className="space-y-1.5">
              <Label htmlFor="course-name">{t.courses.courseName}</Label>
              <Input
                id="course-name"
                value={name}
                onChange={(event) => setName(event.target.value)}
                placeholder="Numerical Methods"
                required
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="course-code">{t.courses.courseCode}</Label>
              <Input
                id="course-code"
                value={code}
                onChange={(event) => setCode(event.target.value)}
                placeholder="CSE401"
              />
            </div>
            <div className="space-y-1.5 sm:col-span-2">
              <Label htmlFor="course-description">{t.courses.description}</Label>
              <Input
                id="course-description"
                value={description}
                onChange={(event) => setDescription(event.target.value)}
              />
            </div>
            <div className="sm:col-span-2">
              <Button type="submit" disabled={creating || !name.trim()}>
                {creating ? t.courses.creating : t.courses.create}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      <section className="space-y-3">
        <h2 className="text-lg font-semibold">{t.courses.myCourses}</h2>
        {courses === null ? (
          <p className="text-sm text-muted-foreground">{t.courses.loading}</p>
        ) : courses.length === 0 ? (
          <Card>
            <CardHeader>
              <CardTitle className="text-base">{t.courses.noCourses}</CardTitle>
              <CardDescription>{t.courses.noCoursesHint}</CardDescription>
            </CardHeader>
          </Card>
        ) : (
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {courses.map((course) => (
              <CourseCard key={course.id} course={course} />
            ))}
          </div>
        )}
      </section>

      <Card>
        <CardHeader className="space-y-1">
          <CardTitle className="text-lg">{t.courses.catalogue}</CardTitle>
          <CardDescription>{t.courses.catalogueHint}</CardDescription>
          <div className="pt-2">
            <Input
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder={t.courses.searchCatalogue}
              className="max-w-sm"
            />
          </div>
        </CardHeader>
        <CardContent>
          {catalogue === null ? (
            <p className="text-sm text-muted-foreground">{t.courses.loading}</p>
          ) : catalogue.length === 0 ? (
            <p className="text-sm text-muted-foreground">{t.courses.noCatalogue}</p>
          ) : (
            <ul className="divide-y divide-border">
              {catalogue.map((course) => (
                <li
                  key={course.id}
                  className="flex flex-wrap items-center justify-between gap-2 py-3"
                >
                  <div className="min-w-0">
                    <Link
                      to={`/courses/${course.id}`}
                      className="font-medium hover:text-primary hover:underline"
                    >
                      {course.name}
                    </Link>
                    <p className="text-xs text-muted-foreground">
                      {course.code || "—"} · {course.topic_count} {t.courses.topics} ·{" "}
                      {course.progress.percent}%
                    </p>
                  </div>
                  <Button
                    size="sm"
                    variant={course.is_selected ? "outline" : "default"}
                    disabled={busyId === course.id}
                    onClick={() => void toggleSelect(course)}
                  >
                    {course.is_selected ? t.courses.remove : t.courses.select}
                  </Button>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
