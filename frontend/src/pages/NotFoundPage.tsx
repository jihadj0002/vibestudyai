import { Link } from "react-router-dom";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useI18n } from "@/i18n";

export function NotFoundPage() {
  const { t } = useI18n();

  return (
    <div className="flex min-h-screen items-center justify-center bg-muted/40 p-4">
      <Card className="w-full max-w-md text-center">
        <CardHeader>
          <CardTitle className="text-4xl">404</CardTitle>
          <CardDescription>{t.placeholder.comingSoon}</CardDescription>
        </CardHeader>
        <CardContent>
          <Link to="/" className="text-sm font-medium text-primary hover:underline">
            {t.nav.home}
          </Link>
        </CardContent>
      </Card>
    </div>
  );
}
