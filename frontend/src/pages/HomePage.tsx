import { AlertCircle, CheckCircle2, XCircle } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useI18n } from "@/i18n";
import { fetchHealth, type HealthResponse } from "@/lib/api";
import { cn } from "@/lib/utils";

export function HomePage() {
  const { t } = useI18n();
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    fetchHealth()
      .then((data) => {
        if (!active) return;
        setHealth(data);
        setError(null);
      })
      .catch((err: unknown) => {
        if (!active) return;
        setError(err instanceof Error ? err.message : String(err));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const healthy = health?.status === "ok";

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <div className="space-y-1">
        <h1 className="text-2xl font-semibold tracking-tight md:text-3xl">{t.home.title}</h1>
        <p className="text-sm text-muted-foreground md:text-base">{t.home.subtitle}</p>
      </div>

      <Card>
        <CardHeader className="flex-row items-center justify-between space-y-0">
          <div className="space-y-1">
            <CardTitle>{t.home.systemStatus}</CardTitle>
            <CardDescription>{t.home.checks}</CardDescription>
          </div>
          <span
            className={cn(
              "inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium",
              loading && "bg-muted text-muted-foreground",
              !loading && healthy && "bg-emerald-500/10 text-emerald-600 dark:text-emerald-400",
              !loading && !healthy && "bg-destructive/10 text-destructive",
            )}
          >
            {loading ? (
              <AlertCircle className="h-3.5 w-3.5" />
            ) : healthy ? (
              <CheckCircle2 className="h-3.5 w-3.5" />
            ) : (
              <XCircle className="h-3.5 w-3.5" />
            )}
            {loading ? t.home.checking : healthy ? "OK" : "Error"}
          </span>
        </CardHeader>
        <CardContent>
          {loading && <p className="text-sm text-muted-foreground">{t.home.checking}</p>}
          {!loading && error && (
            <p className="text-sm text-destructive">
              {t.home.unreachable} ({error})
            </p>
          )}
          {!loading && health && (
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {Object.entries(health.checks).map(([name, check]) => (
                <div
                  key={name}
                  className={cn(
                    "flex items-start justify-between gap-3 rounded-md border p-3",
                    check.status === "ok"
                      ? "border-border bg-background"
                      : "border-destructive/40 bg-destructive/5",
                  )}
                >
                  <div className="min-w-0">
                    <p className="text-sm font-medium capitalize">{name}</p>
                    <p className="truncate text-xs text-muted-foreground" title={check.detail}>
                      {check.detail}
                    </p>
                  </div>
                  <span
                    className={cn(
                      "mt-0.5 h-2.5 w-2.5 shrink-0 rounded-full",
                      check.status === "ok"
                        ? "bg-emerald-500"
                        : check.status === "skipped"
                          ? "bg-muted-foreground"
                          : "bg-destructive",
                    )}
                    title={check.status}
                  />
                </div>
              ))}
            </div>
          )}
          {health && (
            <p className="mt-4 text-xs text-muted-foreground">
              {health.env} · v{health.version} · {health.time}
            </p>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>{t.home.nextTitle}</CardTitle>
          <CardDescription>{t.home.nextBody}</CardDescription>
        </CardHeader>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>{t.home.guestCta}</CardTitle>
          <CardDescription>{t.home.guestHint}</CardDescription>
        </CardHeader>
        <CardContent>
          <Link to="/guest">
            <Button variant="outline">{t.home.guestCta}</Button>
          </Link>
        </CardContent>
      </Card>
    </div>
  );
}
