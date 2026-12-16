"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  BarChart3,
  Building2,
  Calculator,
  Database,
  FolderKanban,
  LayoutDashboard,
  LogOut,
  Menu,
  MessageSquare,
  Settings,
  ShieldCheck,
  X,
} from "lucide-react";
import { useEffect, useState, type ReactNode } from "react";
import { fetchMe, logoutUser } from "@/lib/api";
import type { Organization, User } from "@/types/auth";
import { Button } from "@/components/ui/button";
import { CardGridSkeleton, InlineAlert } from "@/components/ui/states";
import { UnauthorizedView } from "@/components/app-shell/UnauthorizedView";
import { cn } from "@/lib/utils";

const PUBLIC_ROUTES = new Set(["/", "/login", "/register"]);

const NAVIGATION = [
  { label: "Dashboard", href: "/dashboard", icon: LayoutDashboard },
  { label: "Projects", href: "/projects", icon: FolderKanban },
  { label: "New Estimate", href: "/projects/new", icon: Calculator },
  { label: "Scope Builder", href: "/projects/builder", icon: BarChart3 },
  { label: "Companies", href: "/companies", icon: Building2 },
  { label: "Benchmarks", href: "/benchmarks", icon: Database },
  { label: "Data Sources", href: "/data-sources", icon: Database },
  { label: "Chat", href: "/chat", icon: MessageSquare },
  { label: "Settings", href: "/settings", icon: Settings },
];

const ADMIN_NAVIGATION = [
  { label: "Admin", href: "/admin", icon: ShieldCheck },
  { label: "Admin Knowledge", href: "/admin/knowledge", icon: Database },
];

function isActiveRoute(pathname: string, href: string) {
  return pathname === href || pathname.startsWith(`${href}/`);
}

function breadcrumbItems(pathname: string) {
  const segments = pathname.split("/").filter(Boolean);
  if (segments.length === 0) return [{ label: "Home", href: "/" }];

  const labels: Record<string, string> = {
    dashboard: "Dashboard",
    projects: "Projects",
    new: "New Estimate",
    builder: "Scope Builder",
    estimates: "Estimates",
    companies: "Companies",
    compare: "Compare",
    benchmarks: "Benchmarks",
    "data-sources": "Data Sources",
    chat: "Chat",
    history: "History",
    settings: "Settings",
    admin: "Admin",
    knowledge: "Knowledge",
    scope: "Scope",
    reports: "Reports",
    quotations: "Quotations",
    risks: "Risks",
  };

  let href = "";
  return segments.map((segment, index) => {
    href += `/${segment}`;
    return {
      label: labels[segment] || (segment.match(/^[0-9a-f-]{8,}$/i) ? "Details" : segment),
      href: index === segments.length - 1 ? undefined : href,
    };
  });
}

interface AppShellProps {
  children: ReactNode;
}

export function AppShell({ children }: AppShellProps) {
  const pathname = usePathname();
  const router = useRouter();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [user, setUser] = useState<User | null>(null);
  const [organization, setOrganization] = useState<Organization | null>(null);
  const [authLoading, setAuthLoading] = useState(true);
  const [authError, setAuthError] = useState(false);
  const [logoutError, setLogoutError] = useState(false);
  const [logoutPending, setLogoutPending] = useState(false);

  useEffect(() => {
    if (PUBLIC_ROUTES.has(pathname)) {
      setAuthLoading(false);
      return;
    }

    let mounted = true;
    setAuthLoading(true);
    setAuthError(false);
    fetchMe()
      .then((data) => {
        if (!mounted) return;
        setUser(data.user);
        setOrganization(data.organization);
      })
      .catch(() => {
        if (!mounted) return;
        setAuthError(true);
      })
      .finally(() => {
        if (mounted) setAuthLoading(false);
      });

    return () => {
      mounted = false;
    };
  }, [pathname, router]);

  useEffect(() => {
    setMobileOpen(false);
  }, [pathname]);

  if (PUBLIC_ROUTES.has(pathname)) {
    return <>{children}</>;
  }

  const admin = user?.role === "owner" || user?.role === "admin";

  async function handleLogout() {
    setLogoutPending(true);
    setLogoutError(false);
    try {
      await logoutUser();
      router.replace("/login");
    } catch {
      setLogoutError(true);
      setLogoutPending(false);
    }
  }

  const items = breadcrumbItems(pathname);

  if (authLoading) {
    return (
      <main className="mx-auto max-w-7xl space-y-6 px-6 py-8" aria-label="Loading workspace">
        <div className="h-8 w-56 animate-pulse rounded bg-muted" />
        <CardGridSkeleton />
      </main>
    );
  }

  if (authError || !user || !organization) {
    return (
      <main className="mx-auto max-w-3xl px-6 py-16">
        <InlineAlert
          title="Workspace unavailable"
          onRetry={() => {
            setAuthLoading(true);
            setAuthError(false);
            fetchMe()
              .then((data) => {
                setUser(data.user);
                setOrganization(data.organization);
              })
              .catch(() => setAuthError(true))
              .finally(() => setAuthLoading(false));
          }}
        >
          We could not verify your session or load your workspace. Please retry or sign in again.
        </InlineAlert>
        <div className="mt-4 text-center">
          <Button type="button" variant="outline" onClick={() => router.replace("/login")}>
            Go to sign in
          </Button>
        </div>
      </main>
    );
  }

  if (pathname.startsWith("/admin") && !admin) {
    return <UnauthorizedView />;
  }

  const navigation = (
    <nav aria-label="Main navigation" className="space-y-1 px-3">
      {NAVIGATION.map((item) => {
        const Icon = item.icon;
        const active = isActiveRoute(pathname, item.href);
        return (
          <Link
            key={item.href}
            href={item.href}
            aria-current={active ? "page" : undefined}
            className={cn(
              "flex h-10 items-center gap-3 rounded-md px-3 text-sm font-medium transition-colors",
              active
                ? "bg-accent text-accent-foreground"
                : "text-muted-foreground hover:bg-accent hover:text-accent-foreground"
            )}
          >
            <Icon className="h-4 w-4 shrink-0" />
            {item.label}
          </Link>
        );
      })}

      {admin && (
        <>
          <div className="px-3 pb-1 pt-4 text-xs font-semibold uppercase tracking-wide text-muted-foreground">
            Administration
          </div>
          {ADMIN_NAVIGATION.map((item) => {
            const Icon = item.icon;
            const active = isActiveRoute(pathname, item.href);
            return (
              <Link
                key={item.href}
                href={item.href}
                aria-current={active ? "page" : undefined}
                className={cn(
                  "flex h-10 items-center gap-3 rounded-md px-3 text-sm font-medium transition-colors",
                  active
                    ? "bg-accent text-accent-foreground"
                    : "text-muted-foreground hover:bg-accent hover:text-accent-foreground"
                )}
              >
                <Icon className="h-4 w-4 shrink-0" />
                {item.label}
              </Link>
            );
          })}
        </>
      )}
    </nav>
  );

  return (
    <div className="min-h-screen bg-background text-foreground">
      {mobileOpen && (
        <button
          type="button"
          aria-label="Close navigation"
          className="fixed inset-0 z-40 bg-slate-950/30 md:hidden"
          onClick={() => setMobileOpen(false)}
        />
      )}

      <aside
        className={cn(
          "fixed inset-y-0 left-0 z-50 flex w-72 flex-col border-r border-border bg-card transition-transform md:translate-x-0",
          mobileOpen ? "translate-x-0" : "-translate-x-full"
        )}
      >
        <div className="flex h-16 items-center justify-between border-b border-border px-4">
          <Link href="/dashboard" className="flex items-center gap-3">
            <span className="flex h-9 w-9 items-center justify-center rounded-md bg-primary text-primary-foreground">
              <Calculator className="h-5 w-5" />
            </span>
            <span>
              <span className="block text-sm font-semibold">CostIntel AI</span>
              <span className="block max-w-40 truncate text-xs text-muted-foreground">
                {organization?.name || "Loading workspace"}
              </span>
            </span>
          </Link>
          <Button
            type="button"
            variant="ghost"
            size="sm"
            className="md:hidden"
            aria-label="Close navigation"
            onClick={() => setMobileOpen(false)}
          >
            <X className="h-4 w-4" />
          </Button>
        </div>

        <div className="flex-1 overflow-y-auto py-4">{navigation}</div>

        <div className="border-t border-border p-3">
          <div className="mb-2 rounded-md border border-border bg-background p-3">
            <div className="truncate text-sm font-medium">{user?.full_name || "Loading user"}</div>
            <div className="mt-0.5 flex items-center justify-between gap-2">
              <span className="truncate text-xs text-muted-foreground">
                {organization?.name || "Organization"}
              </span>
              {user && (
                <span className="rounded bg-secondary px-1.5 py-0.5 text-[10px] font-semibold uppercase">
                  {user.role}
                </span>
              )}
            </div>
          </div>
          {logoutError && (
            <div className="mb-2">
              <InlineAlert title="Could not sign out">
                Please check your connection and try again.
              </InlineAlert>
            </div>
          )}
          <Button
            type="button"
            variant="outline"
            className="w-full justify-start"
            onClick={handleLogout}
            disabled={logoutPending}
          >
            <LogOut className="h-4 w-4" />
            {logoutPending ? "Signing out..." : "Sign out"}
          </Button>
        </div>
      </aside>

      <div className="md:pl-72">
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-border bg-card/95 px-4 backdrop-blur md:px-6">
          <div className="flex items-center gap-3">
            <Button
              type="button"
              variant="ghost"
              size="sm"
              className="md:hidden"
              aria-label="Open navigation"
              onClick={() => setMobileOpen(true)}
            >
              <Menu className="h-5 w-5" />
            </Button>
            <nav aria-label="Breadcrumb" className="flex min-w-0 items-center gap-1 text-sm">
              {items.map((item, index) => (
                <span key={`${item.label}-${index}`} className="flex min-w-0 items-center gap-1">
                  {index > 0 && <span className="text-muted-foreground">/</span>}
                  {item.href ? (
                    <Link className="text-muted-foreground hover:text-foreground" href={item.href}>
                      {item.label}
                    </Link>
                  ) : (
                    <span className="truncate font-medium text-foreground">{item.label}</span>
                  )}
                </span>
              ))}
            </nav>
          </div>

          {organization && user && (
            <div className="hidden items-center gap-2 sm:flex">
              <span className="max-w-44 truncate text-sm text-muted-foreground">{organization.name}</span>
              <span className="rounded-md border border-border bg-secondary px-2 py-1 text-xs font-semibold uppercase">
                {user.role}
              </span>
            </div>
          )}
        </header>

        <main className="min-h-[calc(100vh-4rem)]">{children}</main>
      </div>
    </div>
  );
}
