import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useI18n } from "@/i18n";
import { useAuth } from "@/lib/auth";

export function LoginPage() {
  const { t } = useI18n();
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await login(email, password);
      navigate("/");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Login failed");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-muted/40 p-4">
      <Card className="w-full max-w-md">
        <CardHeader className="space-y-1">
          <div className="mb-2 flex items-center gap-2">
            <img src="/icon.svg" alt="" className="h-8 w-8" />
            <span className="text-lg font-semibold">{t.brand}</span>
          </div>
          <CardTitle>{t.auth.welcomeBack}</CardTitle>
          <CardDescription>{t.auth.loginSubtitle}</CardDescription>
        </CardHeader>
        <CardContent>
          <form className="space-y-4" onSubmit={handleSubmit}>
            <div className="space-y-1.5">
              <Label htmlFor="email">{t.common.email}</Label>
              <Input
                id="email"
                type="email"
                autoComplete="email"
                placeholder="you@example.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            </div>
            <div className="space-y-1.5">
              <div className="flex items-center justify-between">
                <Label htmlFor="password">{t.common.password}</Label>
                <span className="text-xs text-muted-foreground">{t.common.forgotPassword}</span>
              </div>
              <Input
                id="password"
                type="password"
                autoComplete="current-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
            </div>
            {error && <p className="text-xs text-destructive">{error}</p>}
            <Button type="submit" className="w-full" disabled={submitting}>
              {submitting ? "..." : t.common.signIn}
            </Button>
            <Button type="button" variant="outline" className="w-full" disabled>
              {t.common.continueWithGoogle}
            </Button>
          </form>
          <p className="mt-2 text-center text-sm text-muted-foreground">
            {t.auth.noAccount}{" "}
            <Link to="/register" className="font-medium text-primary hover:underline">
              {t.common.signUp}
            </Link>
          </p>
          <p className="mt-3 text-center text-xs">
            <Link to="/guest" className="font-medium text-primary hover:underline">
              {t.home.guestCta}
            </Link>
          </p>
        </CardContent>
      </Card>
    </div>
  );
}