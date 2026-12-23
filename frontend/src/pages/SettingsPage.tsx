import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useI18n } from "@/i18n";
import { useAuth } from "@/lib/auth";
import { cn } from "@/lib/utils";

const STYLE_OPTIONS = [
  { value: "", label: "Default" },
  { value: "simple", label: "Simple" },
  { value: "detailed", label: "Detailed" },
  { value: "derivation", label: "Mathematical Derivation" },
  { value: "exam", label: "Exam-Oriented" },
  { value: "analogies", label: "Examples and Analogies" },
];

const LANG_OPTIONS = [
  { value: "en", label: "English" },
  { value: "bn", label: "Bengali" },
];

export function SettingsPage() {
  const { t } = useI18n();
  const { user, loading, updateUserProfile } = useAuth();
  const navigate = useNavigate();
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");
  const [form, setForm] = useState({
    bio: "",
    university: "",
    department: "",
    academic_program: "",
    semester: "",
    academic_year: "",
    country: "",
    preferred_language: "en",
    preferred_explanation_style: "",
    learning_objectives: "",
  });

  useEffect(() => {
    if (!loading && !user) {
      navigate("/login");
    }
  }, [loading, user, navigate]);

  useEffect(() => {
    if (user?.profile) {
      setForm({
        bio: user.profile.bio || "",
        university: user.profile.university || "",
        department: user.profile.department || "",
        academic_program: user.profile.academic_program || "",
        semester: user.profile.semester || "",
        academic_year: user.profile.academic_year || "",
        country: user.profile.country || "",
        preferred_language: user.profile.preferred_language || "en",
        preferred_explanation_style: user.profile.preferred_explanation_style || "",
        learning_objectives: user.profile.learning_objectives || "",
      });
    }
  }, [user]);

  const handleChange = (field: string, value: string) => {
    setForm((prev) => ({ ...prev, [field]: value }));
  };

  const handleSave = async () => {
    setSaving(true);
    setMessage("");
    try {
      await updateUserProfile(form);
      setMessage("Profile saved.");
    } catch (err: unknown) {
      setMessage(err instanceof Error ? err.message : "Save failed");
    } finally {
      setSaving(false);
    }
  };

  if (loading || !user) {
    return (
      <div className="flex items-center justify-center py-20">
        <p className="text-muted-foreground">Loading...</p>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div className="space-y-1">
        <h1 className="text-2xl font-semibold tracking-tight md:text-3xl">{t.nav.settings}</h1>
        <p className="text-sm text-muted-foreground">
          {user.email} · {user.role}
        </p>
      </div>

      {user.profile && (
        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <div>
                <CardTitle>Profile</CardTitle>
                <CardDescription>
                  {user.profile.completeness.filled} of {user.profile.completeness.total} fields filled
                </CardDescription>
              </div>
              <span className="text-xs text-muted-foreground">
                {user.profile.completeness.percent}%
              </span>
            </div>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-1.5">
                <Label htmlFor="university">University</Label>
                <Input
                  id="university"
                  value={form.university}
                  onChange={(e) => handleChange("university", e.target.value)}
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="department">Department</Label>
                <Input
                  id="department"
                  value={form.department}
                  onChange={(e) => handleChange("department", e.target.value)}
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="program">Program</Label>
                <Input
                  id="program"
                  value={form.academic_program}
                  onChange={(e) => handleChange("academic_program", e.target.value)}
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="semester">Semester</Label>
                <Input
                  id="semester"
                  value={form.semester}
                  onChange={(e) => handleChange("semester", e.target.value)}
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="year">Academic Year</Label>
                <Input
                  id="year"
                  value={form.academic_year}
                  onChange={(e) => handleChange("academic_year", e.target.value)}
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="country">Country</Label>
                <Input
                  id="country"
                  value={form.country}
                  onChange={(e) => handleChange("country", e.target.value)}
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="language">Preferred Language</Label>
                <select
                  id="language"
                  className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                  value={form.preferred_language}
                  onChange={(e) => handleChange("preferred_language", e.target.value)}
                >
                  {LANG_OPTIONS.map((o) => (
                    <option key={o.value} value={o.value}>
                      {o.label}
                    </option>
                  ))}
                </select>
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="style">Explanation Style</Label>
                <select
                  id="style"
                  className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                  value={form.preferred_explanation_style}
                  onChange={(e) => handleChange("preferred_explanation_style", e.target.value)}
                >
                  {STYLE_OPTIONS.map((o) => (
                    <option key={o.value} value={o.value}>
                      {o.label}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="bio">Bio</Label>
              <textarea
                id="bio"
                className="flex min-h-[80px] w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                value={form.bio}
                onChange={(e) => handleChange("bio", e.target.value)}
              />
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="objectives">Learning Objectives</Label>
              <textarea
                id="objectives"
                className="flex min-h-[80px] w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                value={form.learning_objectives}
                onChange={(e) => handleChange("learning_objectives", e.target.value)}
              />
            </div>

            {message && (
              <p
                className={cn(
                  "text-sm",
                  message === "Profile saved." ? "text-emerald-600" : "text-destructive",
                )}
              >
                {message}
              </p>
            )}

            <Button onClick={handleSave} disabled={saving}>
              {saving ? "Saving..." : "Save"}
            </Button>
          </CardContent>
        </Card>
      )}
    </div>
  );
}