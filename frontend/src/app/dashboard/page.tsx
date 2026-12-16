"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  AlertTriangle,
  BarChart3,
  Building2,
  Calculator,
  FileSearch,
  FolderKanban,
  History,
  LogOut,
  MessageSquare,
  Plus,
  Settings,
  ShieldCheck,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import {
  fetchDashboardSummary,
  fetchMe,
  logoutUser,
} from "@/lib/api";
import type { Organization, User } from "@/types/auth";
import type { DashboardSummary } from "@/types/phase10";

export default function DashboardPage() {
  const router = useRouter();
  const [user, setUser] = useState<User | null>(null);
  const [organization, setOrganization] = useState<Organization | null>(null);
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function loadDashboard() {
      try {
        const [meData, dashData] = await Promise.all([fetchMe(), fetchDashboardSummary()]);
        setUser(meData.user);
        setOrganization(meData.organization);
        setSummary(dashData);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Session expired");
        router.replace("/login");
      } finally {
        setLoading(false);
      }
    }

    loadDashboard();
  }, [router]);

  async function handleLogout() {
    await logoutUser();
    router.push("/login");
  }

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50 text-sm text-slate-600">
        Loading workspace analytics...
      </div>
    );
  }

  if (error || !user || !organization || !summary) {
    return null;
  }

  const categoryChartData = summary.cost_breakdown_by_category.map((item) => ({
    label: `${item.category.slice(0, 18)} (${item.currency})`,
    avgCost: Number(item.average_expected_cost),
    currency: item.currency,
    estimates: item.estimate_count,
  }));

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-6 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-8 w-8 items-center justify-center rounded-md bg-slate-900 text-white">
              <Calculator className="h-4 w-4" />
            </div>
            <div>
              <div className="text-sm font-semibold text-slate-900">CostIntel AI</div>
              <div className="text-xs text-slate-500">{organization.name}</div>
            </div>
          </div>

          <nav className="flex flex-wrap items-center gap-1.5">
            <Button variant="ghost" size="sm" asChild>
              <Link href="/projects">Projects</Link>
            </Button>
            <Button variant="ghost" size="sm" asChild>
              <Link href="/chat">Consultant Chat</Link>
            </Button>
            <Button variant="ghost" size="sm" asChild>
              <Link href="/chat/history">
                <History className="h-3.5 w-3.5" />
                Chat History
              </Link>
            </Button>
            <Button variant="ghost" size="sm" asChild>
              <Link href="/companies">Companies</Link>
            </Button>
            <Button variant="ghost" size="sm" asChild>
              <Link href="/benchmarks">Benchmarks</Link>
            </Button>
            <Button variant="ghost" size="sm" asChild>
              <Link href="/data-sources">Data Sources</Link>
            </Button>
            <Button variant="ghost" size="sm" asChild>
              <Link href="/settings">
                <Settings className="h-3.5 w-3.5" />
                Settings
              </Link>
            </Button>
            {(user.role === "owner" || user.role === "admin") && (
              <Button variant="ghost" size="sm" asChild>
                <Link href="/admin">Admin</Link>
              </Button>
            )}
          </nav>

          <div className="flex items-center gap-3">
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

      <main className="mx-auto max-w-7xl space-y-6 px-6 py-8">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-semibold tracking-tight text-slate-950">
              Organization Cost Intelligence Dashboard
            </h1>
            <p className="text-sm text-slate-600">
              Live backend metrics for {organization.name}. Currencies are never mixed.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Button variant="outline" asChild>
              <Link href="/projects/builder">
                <MessageSquare className="h-4 w-4" />
                Scope Builder
              </Link>
            </Button>
            <Button asChild>
              <Link href="/projects/new">
                <Plus className="h-4 w-4" />
                New Estimate
              </Link>
            </Button>
          </div>
        </div>

        {summary.includes_demo_data && (
          <div className="flex items-start gap-3 rounded-md border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-900">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
            <div>
              <span className="font-semibold">Includes DEMO data:</span> One or more estimates in
              this organization used placeholder <code className="font-mono">DEMO</code> rates.
              Import verified regional rates in Admin before finalizing budgets.
            </div>
          </div>
        )}

        <div className="grid gap-4 md:grid-cols-4">
          <Card>
            <CardHeader className="pb-2">
              <CardDescription>Projects Analyzed</CardDescription>
              <CardTitle className="text-2xl">{summary.projects_analyzed}</CardTitle>
            </CardHeader>
            <CardContent className="text-xs text-slate-500">
              Scoped to {organization.name}
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="pb-2">
              <CardDescription>Cost Estimates</CardDescription>
              <CardTitle className="text-2xl">{summary.estimates_count}</CardTitle>
            </CardHeader>
            <CardContent className="text-xs text-slate-500">
              Deterministic 3-scenario runs
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="pb-2">
              <CardDescription>Quotations Analyzed</CardDescription>
              <CardTitle className="text-2xl">{summary.quotations_count}</CardTitle>
            </CardHeader>
            <CardContent className="text-xs text-slate-500">
              Benchmarked against independent baselines
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="pb-2">
              <CardDescription>Company Intelligence</CardDescription>
              <CardTitle className="text-2xl">
                {summary.company_comparison_activity.total_companies_in_db}
              </CardTitle>
            </CardHeader>
            <CardContent className="text-xs text-slate-500">
              {summary.company_comparison_activity.verified_companies_count} verified ·{" "}
              {summary.company_comparison_activity.demo_companies_count} demo ·{" "}
              {summary.company_comparison_activity.comparison_events_count} org events
            </CardContent>
          </Card>
        </div>

        {summary.is_empty ? (
          <Card className="border-slate-200 bg-white">
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-lg">
                <FolderKanban className="h-5 w-5 text-slate-700" />
                Welcome to {organization.name} — Onboarding Checklist
              </CardTitle>
              <CardDescription>
                No projects, estimates, or quotations exist in your organization yet. Start with
                one of the workflows below:
              </CardDescription>
            </CardHeader>
            <CardContent className="grid gap-4 md:grid-cols-3">
              <div className="rounded-md border border-slate-200 p-4">
                <div className="text-sm font-semibold text-slate-900">
                  1. Describe Scope & Estimate
                </div>
                <p className="mt-1 text-xs text-slate-600">
                  Use the New Project Estimator or Conversational Scope Builder to structure
                  requirements and compute deterministic Min/Expected/Premium costs.
                </p>
                <Button size="sm" className="mt-3" asChild>
                  <Link href="/projects/new">Create First Estimate</Link>
                </Button>
              </div>
              <div className="rounded-md border border-slate-200 p-4">
                <div className="text-sm font-semibold text-slate-900">
                  2. Consult the AI Cost Specialist
                </div>
                <p className="mt-1 text-xs text-slate-600">
                  Ask the AI Project Cost Consultant to break down features, inspect verified
                  sources, and run the deterministic engine.
                </p>
                <Button size="sm" variant="outline" className="mt-3" asChild>
                  <Link href="/chat">Open Consultant Chat</Link>
                </Button>
              </div>
              <div className="rounded-md border border-slate-200 p-4">
                <div className="text-sm font-semibold text-slate-900">
                  3. Verify Regional Benchmarks
                </div>
                <p className="mt-1 text-xs text-slate-600">
                  Inspect India city rates and global benchmarks or import verified CSVs in Admin
                  Data.
                </p>
                <Button size="sm" variant="outline" className="mt-3" asChild>
                  <Link href="/benchmarks">Explore Benchmarks</Link>
                </Button>
              </div>
            </CardContent>
          </Card>
        ) : (
          <>
            <Card>
              <CardHeader>
                <CardTitle className="text-base">
                  Estimated Project Value by Currency (Unmixed)
                </CardTitle>
                <CardDescription>
                  Total and average expected market cost grouped strictly per currency.
                </CardDescription>
              </CardHeader>
              <CardContent>
                {summary.currency_totals.length === 0 ? (
                  <p className="text-sm text-slate-500">
                    Projects exist, but no deterministic cost estimates have been generated yet.
                  </p>
                ) : (
                  <div className="grid gap-4 md:grid-cols-3">
                    {summary.currency_totals.map((ct) => (
                      <div key={ct.currency} className="rounded-md border border-slate-200 p-4">
                        <div className="flex items-center justify-between">
                          <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                            {ct.currency} ({ct.estimate_count} estimates)
                          </span>
                          {ct.includes_demo_data && (
                            <span className="rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-semibold text-amber-800">
                              DEMO
                            </span>
                          )}
                        </div>
                        <div className="mt-2 text-xl font-semibold text-slate-950">
                          {ct.currency} {Number(ct.total_expected_value).toLocaleString()}
                        </div>
                        <div className="mt-1 text-xs text-slate-600">
                          Average: {ct.currency} {Number(ct.average_expected_cost).toLocaleString()}
                        </div>
                        <div className="text-xs text-slate-500">
                          Range: {Number(ct.min_expected_cost).toLocaleString()} –{" "}
                          {Number(ct.max_expected_cost).toLocaleString()}
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>

            <div className="grid gap-6 lg:grid-cols-2">
              <Card className="min-w-0">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-base">
                    <BarChart3 className="h-4 w-4 text-slate-700" />
                    Average Cost by Category & Currency
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  {categoryChartData.length === 0 ? (
                    <p className="text-sm text-slate-500">No category estimate data yet.</p>
                  ) : (
                    <div className="h-64 w-full">
                      <ResponsiveContainer width="100%" height="100%">
                        <BarChart data={categoryChartData}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                          <XAxis dataKey="label" tick={{ fontSize: 11 }} />
                          <YAxis tick={{ fontSize: 11 }} />
                          <Tooltip />
                          <Bar dataKey="avgCost" fill="#0f172a" radius={[4, 4, 0, 0]} />
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                  )}
                </CardContent>
              </Card>

              <Card className="min-w-0">
                <CardHeader>
                  <CardTitle className="text-base">
                    Regional Pricing & Complexity Distribution
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div>
                    <div className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">
                      Regional Pricing Comparison
                    </div>
                    {summary.regional_pricing_comparison.length === 0 ? (
                      <p className="text-sm text-slate-500">No regional estimates yet.</p>
                    ) : (
                      <div className="space-y-2">
                        {summary.regional_pricing_comparison.map((r, idx) => (
                          <div
                            key={`${r.region}-${r.city}-${r.currency}-${idx}`}
                            className="flex flex-wrap items-center justify-between gap-2 rounded border border-slate-200 px-3 py-2 text-sm"
                          >
                            <span>
                              {r.region}
                              {r.city ? ` · ${r.city}` : ""}{" "}
                              {r.uses_demo_rates && (
                                <span className="ml-1 rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-semibold text-amber-800">
                                  DEMO
                                </span>
                              )}
                            </span>
                            <span className="font-medium text-slate-900">
                              {r.currency} {Number(r.average_expected_cost).toLocaleString()} avg (
                              {r.estimate_count})
                            </span>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>

                  <div>
                    <div className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">
                      Project Complexity Distribution
                    </div>
                    {summary.complexity_distribution.length === 0 ? (
                      <p className="text-sm text-slate-500">No requirement complexity data yet.</p>
                    ) : (
                      <div className="flex flex-wrap gap-2">
                        {summary.complexity_distribution.map((c) => (
                          <span
                            key={c.complexity}
                            className="rounded-md border border-slate-200 bg-slate-50 px-3 py-1 text-xs font-medium text-slate-800"
                          >
                            {c.complexity}: {c.count}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                </CardContent>
              </Card>
            </div>

            <div className="grid gap-6 lg:grid-cols-2">
              <Card className="min-w-0">
                <CardHeader>
                  <CardTitle className="text-base">Recent Estimates</CardTitle>
                </CardHeader>
                <CardContent className="space-y-2">
                  {summary.recent_estimates.length === 0 ? (
                    <p className="text-sm text-slate-500">No estimates yet.</p>
                  ) : (
                    summary.recent_estimates.map((est) => (
                      <div
                        key={est.id}
                        className="flex flex-wrap items-center justify-between gap-3 rounded-md border border-slate-200 p-3 text-sm"
                      >
                        <div>
                          <div className="font-medium text-slate-900">
                            {est.project_name}
                            {est.uses_demo_rates && (
                              <span className="ml-2 rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-semibold text-amber-800">
                                DEMO
                              </span>
                            )}
                          </div>
                          <div className="text-xs text-slate-500">
                            {est.region}
                            {est.city ? ` (${est.city})` : ""} · Confidence:{" "}
                            {est.confidence_level}
                          </div>
                        </div>
                        <div className="flex items-center gap-2">
                          <span className="font-semibold text-slate-900">
                            {est.currency} {Number(est.expected_total).toLocaleString()}
                          </span>
                          <Button variant="outline" size="sm" asChild>
                            <Link href={`/estimates/${est.id}`}>View</Link>
                          </Button>
                          <Button variant="ghost" size="sm" asChild>
                            <Link href={`/projects/${est.project_id}/reports`}>Reports</Link>
                          </Button>
                        </div>
                      </div>
                    ))
                  )}
                </CardContent>
              </Card>

              <Card className="min-w-0">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-base">
                    <FileSearch className="h-4 w-4 text-slate-700" />
                    Recent Quotation Analyses
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-2">
                  {summary.recent_quotations.length === 0 ? (
                    <p className="text-sm text-slate-500">No quotations uploaded yet.</p>
                  ) : (
                    summary.recent_quotations.map((q) => (
                      <div
                        key={q.id}
                        className="flex flex-wrap items-center justify-between gap-3 rounded-md border border-slate-200 p-3 text-sm"
                      >
                        <div>
                          <div className="font-medium text-slate-900">
                            {q.vendor_name} — {q.project_name}
                          </div>
                          <div className="text-xs text-slate-500">
                            Status: {q.status} · {q.findings_count} risk findings
                          </div>
                        </div>
                        <div className="flex items-center gap-2">
                          <span className="font-semibold text-slate-900">
                            {q.quoted_amount
                              ? `${q.currency} ${Number(q.quoted_amount).toLocaleString()}`
                              : "not found"}
                          </span>
                          <Button variant="outline" size="sm" asChild>
                            <Link href={`/projects/${q.project_id}/quotations/${q.id}`}>
                              Inspect
                            </Link>
                          </Button>
                        </div>
                      </div>
                    ))
                  )}
                </CardContent>
              </Card>
            </div>
          </>
        )}

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-sm font-medium text-slate-700">
              <ShieldCheck className="h-4 w-4" />
              Tenant Isolation & Verification Notice
            </CardTitle>
          </CardHeader>
          <CardContent className="flex flex-wrap items-center justify-between gap-4 text-xs text-slate-600">
            <span>
              All dashboard figures come exclusively from your organization&apos;s PostgreSQL/DB
              records. No estimates are generated by LLMs.
            </span>
            <div className="flex gap-2">
              <Button variant="outline" size="sm" asChild>
                <Link href="/projects">
                  <Building2 className="h-3.5 w-3.5" />
                  Saved Projects
                </Link>
              </Button>
            </div>
          </CardContent>
        </Card>
      </main>
    </div>
  );
}
