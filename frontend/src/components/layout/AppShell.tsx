import {
  BookOpen,
  Bot,
  ClipboardList,
  FileText,
  GraduationCap,
  Languages,
  LayoutDashboard,
  LogOut,
  MessageSquare,
  Settings,
  Wallet,
  type LucideIcon,
} from "lucide-react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";

import { ThemeToggle } from "@/components/theme-toggle";
import { Button } from "@/components/ui/button";
import { useI18n } from "@/i18n";
import { useAuth } from "@/lib/auth";
import { cn } from "@/lib/utils";

interface NavItem {
  to: string;
  key: "home" | "chat" | "courses" | "materials" | "assignments" | "exams" | "activity" | "wallet" | "settings";
  icon: LucideIcon;
}

const NAV_ITEMS: NavItem[] = [
  { to: "/", key: "home", icon: LayoutDashboard },
  { to: "/chat", key: "chat", icon: MessageSquare },
  { to: "/courses", key: "courses", icon: BookOpen },
  { to: "/materials", key: "materials", icon: FileText },
  { to: "/assignments", key: "assignments", icon: ClipboardList },
  { to: "/exams", key: "exams", icon: GraduationCap },
  { to: "/activity", key: "activity", icon: Bot },
  { to: "/wallet", key: "wallet", icon: Wallet },
  { to: "/settings", key: "settings", icon: Settings },
];

const MOBILE_ITEMS = NAV_ITEMS.slice(0, 5);

export function AppShell() {
  const { t, lang, toggleLang } = useI18n();
  const { user, loading, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  return (
    <div className="flex min-h-screen bg-background text-foreground">
      <aside className="hidden w-64 shrink-0 flex-col border-r border-border bg-card md:flex">
        <div className="flex h-14 items-center gap-2 border-b border-border px-4">
          <img src="/icon.svg" alt="" className="h-7 w-7" />
          <span className="text-base font-semibold tracking-tight">{t.brand}</span>
        </div>
        <nav className="flex-1 space-y-1 overflow-y-auto p-3">
          {NAV_ITEMS.map(({ to, key, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === "/"}
              className={({ isActive }) =>
                cn(
                  "flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors",
                  isActive
                    ? "bg-primary/10 text-primary"
                    : "text-muted-foreground hover:bg-muted hover:text-foreground",
                )
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
              <span>{t.nav[key]}</span>
            </NavLink>
          ))}
        </nav>
        <div className="border-t border-border p-4 text-xs text-muted-foreground">
          v0.1.0 · Day 7
        </div>
      </aside>

      <div className="flex min-h-screen w-full min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-10 flex h-14 items-center justify-between gap-2 border-b border-border bg-background/85 px-4 backdrop-blur">
          <div className="flex items-center gap-2 md:hidden">
            <img src="/icon.svg" alt="" className="h-7 w-7" />
            <span className="font-semibold">{t.brand}</span>
          </div>
          <div className="hidden text-sm text-muted-foreground md:block">
            {user ? user.email : t.tagline}
          </div>
          <div className="flex items-center gap-1">
            <Button variant="ghost" size="sm" onClick={toggleLang} aria-label="Toggle language">
              <Languages className="h-4 w-4" />
              <span>{lang === "en" ? "বাং" : "EN"}</span>
            </Button>
            <ThemeToggle />
            {loading ? null : user ? (
              <>
                <span className="hidden text-sm text-muted-foreground md:inline">
                  {user.email}
                </span>
                <Button variant="ghost" size="icon" onClick={handleLogout} aria-label="Sign out">
                  <LogOut className="h-4 w-4" />
                </Button>
              </>
            ) : (
              <Button variant="outline" size="sm" onClick={() => navigate("/login")}>
                {t.common.signIn}
              </Button>
            )}
          </div>
        </header>

        <main className="flex-1 p-4 pb-20 md:p-8 md:pb-8">
          <Outlet />
        </main>
      </div>

      <nav className="fixed inset-x-0 bottom-0 z-20 flex items-center justify-around border-t border-border bg-card md:hidden">
        {MOBILE_ITEMS.map(({ to, key, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === "/"}
            className={({ isActive }) =>
              cn(
                "flex flex-1 flex-col items-center gap-1 py-2 text-[10px] font-medium",
                isActive ? "text-primary" : "text-muted-foreground",
              )
            }
          >
            <Icon className="h-4 w-4" />
            <span>{t.nav[key]}</span>
          </NavLink>
        ))}
      </nav>
    </div>
  );
}