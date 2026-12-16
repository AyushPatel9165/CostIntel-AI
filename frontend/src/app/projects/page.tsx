"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  ArrowLeft,
  ArrowUpDown,
  FileSpreadsheet,
  FileUp,
  FolderKanban,
  Layers,
  Plus,
  Search,
  ShieldAlert,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { CardGridSkeleton, EmptyState, ErrorBanner } from "@/components/ui/states";
import { fetchProjects } from "@/lib/api";
import type { Project } from "@/types/auth";

const PROJECT_STATUSES = ["draft", "scoped", "estimated", "archived"] as const;
type ProjectStatusFilter = "all" | (typeof PROJECT_STATUSES)[number];
type ProjectSort = "updated-desc" | "updated-asc" | "name-asc" | "created-desc";

function projectStatusClass(status: string) {
  switch (status) {
    case "draft":
      return "border-slate-200 bg-slate-100 text-slate-700";
    case "scoped":
      return "border-blue-200 bg-blue-50 text-blue-800";
    case "estimated":
      return "border-emerald-200 bg-emerald-50 text-emerald-800";
    case "archived":
      return "border-amber-200 bg-amber-50 text-amber-800";
    default:
      return "border-border bg-muted text-muted-foreground";
  }
}

export default function SavedProjectsPage() {
  const router = useRouter();
  const [projects, setProjects] = useState<Project[]>([]);
  const [search, setSearch] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("all");
  const [currencyFilter, setCurrencyFilter] = useState("all");
  const [statusFilter, setStatusFilter] = useState<ProjectStatusFilter>("all");
  const [sortBy, setSortBy] = useState<ProjectSort>("updated-desc");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<unknown>(null);

  const loadProjects = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setProjects(await fetchProjects());
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadProjects();
  }, [loadProjects]);

  const categories = useMemo(
    () => Array.from(new Set(projects.map((p) => p.category))).sort(),
    [projects]
  );
  const currencies = useMemo(
    () => Array.from(new Set(projects.map((p) => p.currency))).sort(),
    [projects]
  );

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return projects.filter((p) => {
      if (categoryFilter !== "all" && p.category !== categoryFilter) return false;
      if (currencyFilter !== "all" && p.currency !== currencyFilter) return false;
      if (statusFilter !== "all" && p.status !== statusFilter) return false;
      if (!q) return true;
      return (
        p.name.toLowerCase().includes(q) ||
        (p.description || "").toLowerCase().includes(q) ||
        p.target_country.toLowerCase().includes(q) ||
        p.category.toLowerCase().includes(q) ||
        p.status.toLowerCase().includes(q)
      );
    });
  }, [projects, search, categoryFilter, currencyFilter, statusFilter]);

  const sortedProjects = useMemo(() => {
    const result = [...filtered];
    result.sort((left, right) => {
      if (sortBy === "name-asc") return left.name.localeCompare(right.name);
      if (sortBy === "created-desc") {
        return Date.parse(right.created_at) - Date.parse(left.created_at);
      }
      const direction = sortBy === "updated-desc" ? -1 : 1;
      return direction * (Date.parse(left.updated_at) - Date.parse(right.updated_at));
    });
    return result;
  }, [filtered, sortBy]);

  return (
    <div className="py-8 text-slate-900">
      <div className="mx-auto max-w-6xl space-y-6 px-6 py-8">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <Button variant="outline" size="sm" asChild>
              <Link href="/dashboard">
                <ArrowLeft className="h-4 w-4" />
                Dashboard
              </Link>
            </Button>
            <div>
              <h1 className="text-2xl font-semibold text-slate-950">Projects</h1>
              <p className="text-sm text-slate-600">
                {loading ? "Loading projects..." : `${projects.length} projects · ${sortedProjects.length} shown`}
              </p>
            </div>
          </div>
          <div className="flex gap-2">
            <Button variant="outline" asChild>
              <Link href="/projects/builder">Scope Builder</Link>
            </Button>
            <Button asChild>
              <Link href="/projects/new">
                <Plus className="h-4 w-4" />
                New Estimate
              </Link>
            </Button>
          </div>
        </div>

        <Card>
          <CardContent className="grid gap-3 pt-6 md:grid-cols-4">
            <div className="relative md:col-span-2">
              <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
              <Input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search project name, description, or region..."
                className="pl-9"
              />
            </div>
            <select
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value)}
              className="h-9 rounded-md border border-slate-300 bg-white px-3 text-sm"
            >
              <option value="all">All Categories</option>
              {categories.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
            <select
              value={currencyFilter}
              onChange={(e) => setCurrencyFilter(e.target.value)}
              className="h-9 rounded-md border border-slate-300 bg-white px-3 text-sm"
            >
              <option value="all">All Currencies</option>
              {currencies.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
            <select
              aria-label="Filter by status"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value as ProjectStatusFilter)}
              className="h-9 rounded-md border border-slate-300 bg-white px-3 text-sm"
            >
              <option value="all">All Statuses</option>
              {PROJECT_STATUSES.map((status) => (
                <option key={status} value={status}>
                  {status.charAt(0).toUpperCase() + status.slice(1)}
                </option>
              ))}
            </select>
            <label className="relative">
              <ArrowUpDown className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
              <select
                aria-label="Sort projects"
                value={sortBy}
                onChange={(e) => setSortBy(e.target.value as ProjectSort)}
                className="h-9 rounded-md border border-slate-300 bg-white pl-9 pr-3 text-sm"
              >
                <option value="updated-desc">Recently updated</option>
                <option value="updated-asc">Least recently updated</option>
                <option value="created-desc">Recently created</option>
                <option value="name-asc">Name A–Z</option>
              </select>
            </label>
          </CardContent>
        </Card>

        {error !== null && <ErrorBanner error={error} onRetry={() => void loadProjects()} />}

        {loading ? (
          <CardGridSkeleton />
        ) : projects.length === 0 ? (
          <EmptyState
            title="No projects yet"
            description="Start an estimate or analyze a project scope to create your first project."
            icon={<FolderKanban className="h-5 w-5" />}
            primaryAction={{ label: "Create estimate", onClick: () => router.push("/projects/new") }}
            secondaryAction={{ label: "Open scope builder", onClick: () => router.push("/projects/builder") }}
          />
        ) : sortedProjects.length === 0 ? (
          <EmptyState
            title="No matching projects"
            description="Try changing your search or filters to see more projects."
            icon={<Search className="h-5 w-5" />}
            primaryAction={{
              label: "Clear filters",
              onClick: () => {
                setSearch("");
                setCategoryFilter("all");
                setCurrencyFilter("all");
                setStatusFilter("all");
              },
            }}
          />
        ) : (
          <div className="grid gap-4">
            {sortedProjects.map((p) => (
              <Card key={p.id}>
                <CardHeader className="flex flex-row flex-wrap items-start justify-between gap-4">
                  <div>
                    <CardTitle className="text-lg">
                      <Link className="hover:underline" href={`/projects/${p.id}`}>{p.name}</Link>
                    </CardTitle>
                    <CardDescription>
                      {p.category} · {p.target_country}
                      {p.target_city ? ` (${p.target_city})` : ""} · {p.currency}
                    </CardDescription>
                    <span className={`mt-2 inline-flex rounded-full border px-2.5 py-0.5 text-xs font-medium capitalize ${projectStatusClass(p.status)}`}>
                      {p.status}
                    </span>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <Button size="sm" asChild>
                      <Link href={`/projects/${p.id}`}>Open project</Link>
                    </Button>
                    <Button variant="outline" size="sm" asChild>
                      <Link href={`/projects/${p.id}/scope`}>
                        <Layers className="h-3.5 w-3.5" />
                        Scope
                      </Link>
                    </Button>
                    <Button variant="outline" size="sm" asChild>
                      <Link href={`/projects/${p.id}/quotations/upload`}>
                        <FileUp className="h-3.5 w-3.5" />
                        Upload Quote
                      </Link>
                    </Button>
                    <Button variant="outline" size="sm" asChild>
                      <Link href={`/projects/${p.id}/risks`}>
                        <ShieldAlert className="h-3.5 w-3.5" />
                        Risks
                      </Link>
                    </Button>
                    <Button size="sm" asChild>
                      <Link href={`/projects/${p.id}/reports`}>
                        <FileSpreadsheet className="h-3.5 w-3.5" />
                        Reports
                      </Link>
                    </Button>
                  </div>
                </CardHeader>
                {p.description && (
                  <CardContent className="text-sm text-slate-600">{p.description}</CardContent>
                )}
              </Card>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
