"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Building2, Calculator, FolderKanban, LogOut, Plus, ShieldCheck } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import {
  clearStoredToken,
  fetchMe,
  fetchProjectEstimates,
  fetchProjects,
  getStoredToken,
} from "@/lib/api";
import type { Organization, Project, User } from "@/types/auth";

export default function DashboardPage() {
  const router = useRouter();
  const [user, setUser] = useState<User | null>(null);
  const [organization, setOrganization] = useState<Organization | null>(null);
  const [projects, setProjects] = useState<Project[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const token = getStoredToken();
    if (!token) {
      router.replace("/login");
      return;
    }

    async function loadDashboard() {
      try {
        const [meData, projectData] = await Promise.all([fetchMe(), fetchProjects()]);
        setUser(meData.user);
        setOrganization(meData.organization);
        setProjects(projectData);
      } catch (err) {
        clearStoredToken();
        setError(err instanceof Error ? err.message : "Session expired");
        router.replace("/login");
      } finally {
        setLoading(false);
      }
    }

    loadDashboard();
  }, [router]);

  function handleLogout() {
    clearStoredToken();
    router.push("/login");
  }

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50 text-sm text-slate-600">
        Loading workspace...
      </div>
    );
  }

  if (error || !user || !organization) {
    return null;
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-8 w-8 items-center justify-center rounded-md bg-slate-900 text-white">
              <Calculator className="h-4 w-4" />
            </div>
            <div>
              <div className="text-sm font-semibold text-slate-900">CostIntel AI</div>
              <div className="text-xs text-slate-500">{organization.name}</div>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <Button variant="ghost" size="sm" asChild>
              <Link href="/chat">Consultant Chat</Link>
            </Button>
            <Button variant="ghost" size="sm" asChild>
              <Link href="/companies">Companies</Link>
            </Button>
            <Button variant="ghost" size="sm" asChild>
              <Link href="/benchmarks">Benchmarks</Link>
            </Button>
            <Button variant="ghost" size="sm" asChild>
              <Link href="/admin">Admin Data</Link>
            </Button>
            <div className="text-right">
              <div className="text-sm font-medium text-slate-900">{user.full_name}</div>
              <div className="text-xs uppercase tracking-wide text-slate-500">{user.role}</div>
            </div>
            <Button variant="outline" size="sm" onClick={handleLogout}>
              <LogOut className="h-4 w-4" />
              Sign out
            </Button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl space-y-6 px-6 py-8">
        <div className="grid gap-4 md:grid-cols-3">
          <Card>
            <CardHeader className="pb-2">
              <CardDescription>Projects Analyzed</CardDescription>
              <CardTitle className="text-2xl">{projects.length}</CardTitle>
            </CardHeader>
            <CardContent className="text-xs text-slate-500">
              Live count from PostgreSQL for {organization.name}
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="pb-2">
              <CardDescription>Organization Market</CardDescription>
              <CardTitle className="flex items-center gap-2 text-xl">
                <Building2 className="h-4 w-4 text-slate-600" />
                {organization.city ? `${organization.city}, ${organization.country}` : organization.country}
              </CardTitle>
            </CardHeader>
            <CardContent className="text-xs text-slate-500">
              Slug: {organization.slug}
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="pb-2">
              <CardDescription>Access Control</CardDescription>
              <CardTitle className="flex items-center gap-2 text-xl capitalize">
                <ShieldCheck className="h-4 w-4 text-slate-600" />
                {user.role}
              </CardTitle>
            </CardHeader>
            <CardContent className="text-xs text-slate-500">
              Organization-isolated workspace
            </CardContent>
          </Card>
        </div>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle>Projects</CardTitle>
              <CardDescription>
                Saved IT and AI project estimates scoped to your organization.
              </CardDescription>
            </div>
            <Button size="sm" variant="outline" asChild>
              <Link href="/projects/builder">AI Project Builder</Link>
            </Button>
            <Button size="sm" asChild>
              <Link href="/projects/new">
                <Plus className="h-4 w-4" />
                New Project Estimate
              </Link>
            </Button>
          </CardHeader>
          <CardContent>
            {projects.length === 0 ? (
              <div className="flex flex-col items-center justify-center rounded-md border border-dashed border-slate-300 bg-slate-50/70 px-6 py-12 text-center">
                <FolderKanban className="mb-3 h-8 w-8 text-slate-400" />
                <h4 className="text-sm font-semibold text-slate-900">No projects yet</h4>
                <p className="mt-1 max-w-md text-sm text-slate-600">
                  Run the deterministic cost estimation engine to generate minimum, expected, and
                  premium project scenarios.
                </p>
                <Button className="mt-4" size="sm" asChild>
                  <Link href="/projects/new">Create First Estimate</Link>
                </Button>
              </div>
            ) : (
              <div className="divide-y divide-slate-200 rounded-md border">
                {projects.map((project) => (
                  <div key={project.id} className="flex items-center justify-between px-4 py-3">
                    <div>
                      <div className="text-sm font-medium text-slate-900">{project.name}</div>
                      <div className="text-xs text-slate-500">
                        {project.category} · {project.target_city || project.target_country} ({project.currency})
                      </div>
                    </div>
                    <div className="flex items-center gap-3">
                      <span className="rounded bg-slate-100 px-2 py-0.5 text-xs font-medium uppercase text-slate-700">
                        {project.status}
                      </span>
                      <Button variant="outline" size="sm" asChild>
                        <Link href={`/projects/${project.id}/scope`}>Scope</Link>
                      </Button>
                      <Button variant="outline" size="sm" asChild>
                        <Link href={`/projects/${project.id}/quotations/upload`}>Upload Quote</Link>
                      </Button>
                      <Button variant="outline" size="sm" asChild>
                        <Link href={`/projects/${project.id}/risks`}>Risks</Link>
                      </Button>
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={async () => {
                          const list = await fetchProjectEstimates(project.id);
                          if (list.length > 0) {
                            router.push(`/estimates/${list[0].id}`);
                          }
                        }}
                      >
                        View Estimate
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </main>
    </div>
  );
}
