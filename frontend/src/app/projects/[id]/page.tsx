"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import {
  ArrowUpRight,
  Calculator,
  FileText,
  FolderKanban,
  Layers,
  ShieldAlert,
  Upload,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { CurrencyValue } from "@/components/ui/formatted-value";
import { CardGridSkeleton, EmptyState, ErrorBanner, InlineAlert } from "@/components/ui/states";
import {
  fetchProject,
  fetchProjectEstimates,
  fetchProjectQuotations,
  fetchProjectReports,
  fetchProjectRisks,
  fetchProjectScope,
  fetchSimilarProjects,
} from "@/lib/api";
import type { Project } from "@/types/auth";
import type { CostEstimate } from "@/types/estimate";
import type { SimilarProjectItem } from "@/types/knowledge";
import type { RiskFinding, QuotationRecord } from "@/types/quotation";
import type { ProjectReportItem } from "@/types/phase10";
import type { ScopeBreakdown } from "@/types/requirement";

type ActivityItem = {
  id: string;
  title: string;
  detail: string;
  createdAt: string;
  href: string;
};

function StatusBadge({ status }: { status: string }) {
  const styles: Record<string, string> = {
    draft: "border-slate-200 bg-slate-100 text-slate-700",
    scoped: "border-blue-200 bg-blue-50 text-blue-800",
    estimated: "border-emerald-200 bg-emerald-50 text-emerald-800",
    archived: "border-amber-200 bg-amber-50 text-amber-800",
  };
  return (
    <span
      className={`inline-flex rounded-full border px-2.5 py-1 text-xs font-semibold capitalize ${styles[status] || "border-border bg-muted text-muted-foreground"}`}
    >
      {status}
    </span>
  );
}

function formatDate(value: string) {
  const date = new Date(value);
  return Number.isNaN(date.getTime())
    ? "Date unavailable"
    : new Intl.DateTimeFormat(undefined, { dateStyle: "medium" }).format(date);
}

export default function ProjectOverviewPage() {
  const { id: projectId } = useParams<{ id: string }>();
  const router = useRouter();
  const [project, setProject] = useState<Project | null>(null);
  const [scope, setScope] = useState<ScopeBreakdown | null>(null);
  const [estimates, setEstimates] = useState<CostEstimate[]>([]);
  const [quotations, setQuotations] = useState<QuotationRecord[]>([]);
  const [risks, setRisks] = useState<RiskFinding[]>([]);
  const [reports, setReports] = useState<ProjectReportItem[]>([]);
  const [similarProjects, setSimilarProjects] = useState<SimilarProjectItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<unknown>(null);
  const [relatedError, setRelatedError] = useState(false);

  const loadProject = useCallback(async () => {
    setLoading(true);
    setError(null);
    setRelatedError(false);
    setProject(null);
    setScope(null);
    setEstimates([]);
    setQuotations([]);
    setRisks([]);
    setReports([]);
    setSimilarProjects([]);
    try {
      setProject(await fetchProject(projectId));
      const results = await Promise.allSettled([
        fetchProjectScope(projectId),
        fetchProjectEstimates(projectId),
        fetchProjectQuotations(projectId),
        fetchProjectRisks(projectId),
        fetchProjectReports(projectId),
        fetchSimilarProjects(projectId),
      ] as const);
      const [scopeResult, estimatesResult, quotationsResult, risksResult, reportsResult, similarResult] =
        results;
      if (scopeResult.status === "fulfilled") setScope(scopeResult.value);
      if (estimatesResult.status === "fulfilled") setEstimates(estimatesResult.value);
      if (quotationsResult.status === "fulfilled") setQuotations(quotationsResult.value);
      if (risksResult.status === "fulfilled") setRisks(risksResult.value);
      if (reportsResult.status === "fulfilled") setReports(reportsResult.value);
      if (similarResult.status === "fulfilled") setSimilarProjects(similarResult.value);
      setRelatedError(results.some((result) => result.status === "rejected"));
    } catch (loadError) {
      setError(loadError);
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  useEffect(() => {
    void loadProject();
  }, [loadProject]);

  const activity = useMemo<ActivityItem[]>(() => {
    const items: ActivityItem[] = [
      ...estimates.map((estimate) => ({
        id: `estimate-${estimate.id}`,
        title: "Estimate generated",
        detail: `${estimate.currency} expected cost`,
        createdAt: estimate.created_at,
        href: `/estimates/${estimate.id}`,
      })),
      ...quotations.map((quotation) => ({
        id: `quotation-${quotation.id}`,
        title: `Quotation ${quotation.status}`,
        detail: quotation.vendor_name,
        createdAt: quotation.created_at,
        href: `/projects/${projectId}/quotations/${quotation.id}`,
      })),
      ...reports.map((report) => ({
        id: `report-${report.id}`,
        title: `${report.report_format.toUpperCase()} report generated`,
        detail: report.title,
        createdAt: report.created_at,
        href: `/projects/${projectId}/reports`,
      })),
    ];
    return items
      .sort((left, right) => Date.parse(right.createdAt) - Date.parse(left.createdAt))
      .slice(0, 6);
  }, [estimates, projectId, quotations, reports]);

  if (loading) {
    return (
      <div className="mx-auto max-w-7xl space-y-6 px-6 py-8">
        <div className="h-8 w-64 animate-pulse rounded bg-muted" />
        <CardGridSkeleton cards={4} />
      </div>
    );
  }

  if (error || !project) {
    return (
      <div className="mx-auto max-w-3xl px-6 py-16">
        <ErrorBanner error={error || new Error("Project not found")} onRetry={() => void loadProject()} />
      </div>
    );
  }

  const projectScope = scope;

  return (
    <div className="mx-auto max-w-7xl space-y-6 px-6 py-8">
      <header className="flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-3">
            <h1 className="text-2xl font-semibold tracking-tight">{project.name}</h1>
            <StatusBadge status={project.status} />
          </div>
          <p className="mt-1 text-sm text-muted-foreground">
            {project.category} · {project.target_country}
            {project.target_city ? `, ${project.target_city}` : ""} · {project.currency}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button variant="outline" asChild>
            <Link href={`/projects/${projectId}/scope`}>
              <Layers className="h-4 w-4" />
              Edit / Analyze Scope
            </Link>
          </Button>
          <Button asChild>
            <Link href={`/projects/${projectId}/scope`}>
              <Calculator className="h-4 w-4" />
              Generate Estimate
            </Link>
          </Button>
        </div>
      </header>

      {relatedError && (
        <InlineAlert
          title="Some project details could not be loaded"
          onRetry={() => void loadProject()}
        >
          The overview is showing the data that was available. Retry to refresh related sections.
        </InlineAlert>
      )}

      <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 2xl:grid-cols-6" aria-label="Project totals">
        {[
          { label: "WBS modules", value: projectScope?.modules.length ?? 0, icon: Layers },
          { label: "WBS tasks", value: projectScope?.tasks.length ?? 0, icon: FolderKanban },
          { label: "Estimates", value: estimates.length, icon: Calculator },
          { label: "Quotations", value: quotations.length, icon: Upload },
          { label: "Risk findings", value: risks.length, icon: ShieldAlert },
          { label: "Reports", value: reports.length, icon: FileText },
        ].map((item) => {
          const Icon = item.icon;
          return (
            <Card key={item.label}>
              <CardContent className="flex items-center justify-between p-5">
                <div>
                  <p className="text-sm text-muted-foreground">{item.label}</p>
                  <p className="mt-1 text-2xl font-semibold tabular-nums">{item.value}</p>
                </div>
                <span className="rounded-md bg-muted p-2 text-muted-foreground">
                  <Icon className="h-5 w-5" />
                </span>
              </CardContent>
            </Card>
          );
        })}
      </section>

      <section className="grid gap-6 lg:grid-cols-[1.4fr_1fr]">
        <Card>
          <CardHeader>
            <CardTitle>Project overview</CardTitle>
            <CardDescription>{project.description || "No project description provided."}</CardDescription>
          </CardHeader>
          <CardContent className="grid gap-4 text-sm sm:grid-cols-2">
            <div>
              <div className="text-muted-foreground">Created</div>
              <div className="mt-1 font-medium">{formatDate(project.created_at)}</div>
            </div>
            <div>
              <div className="text-muted-foreground">Last updated</div>
              <div className="mt-1 font-medium">{formatDate(project.updated_at)}</div>
            </div>
            <div>
              <div className="text-muted-foreground">Target market</div>
              <div className="mt-1 font-medium">
                {project.target_country}{project.target_city ? ` · ${project.target_city}` : ""}
              </div>
            </div>
            <div>
              <div className="text-muted-foreground">Currency</div>
              <div className="mt-1 font-medium">{project.currency}</div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Next steps</CardTitle>
            <CardDescription>Continue the project workflow.</CardDescription>
          </CardHeader>
          <CardContent className="grid gap-2 sm:grid-cols-2 lg:grid-cols-1">
            <Button variant="outline" className="justify-start" asChild>
              <Link href={`/projects/${projectId}/scope`}><Layers className="h-4 w-4" />Edit / Analyze Scope</Link>
            </Button>
            <Button variant="outline" className="justify-start" asChild>
              <Link href={`/projects/${projectId}/scope`}><Calculator className="h-4 w-4" />Generate Estimate</Link>
            </Button>
            <Button variant="outline" className="justify-start" asChild>
              <Link href={`/projects/${projectId}/quotations/upload`}><Upload className="h-4 w-4" />Upload Quotation</Link>
            </Button>
            <Button variant="outline" className="justify-start" asChild>
              <Link href={`/projects/${projectId}/risks`}><ShieldAlert className="h-4 w-4" />View Risks ({risks.length})</Link>
            </Button>
            <Button variant="outline" className="justify-start" asChild>
              <Link href={`/projects/${projectId}/reports`}><FileText className="h-4 w-4" />Generate Report</Link>
            </Button>
          </CardContent>
        </Card>
      </section>

      <section className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Recent estimates</CardTitle>
            <CardDescription>{estimates.length} saved estimate{estimates.length === 1 ? "" : "s"}</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {estimates.length === 0 ? (
              <EmptyState
                title="No estimates yet"
                description="Edit the scope to generate a deterministic estimate."
                primaryAction={{ label: "Edit scope", onClick: () => router.push(`/projects/${projectId}/scope`) }}
                className="min-h-40"
              />
            ) : (
              [...estimates]
                .sort((a, b) => Date.parse(b.created_at) - Date.parse(a.created_at))
                .slice(0, 4)
                .map((estimate) => (
                  <Link key={estimate.id} href={`/estimates/${estimate.id}`} className="flex items-center justify-between gap-3 rounded-md border p-3 transition-colors hover:bg-accent">
                    <span className="min-w-0">
                      <span className="block font-medium">{formatDate(estimate.created_at)}</span>
                      <span className="text-xs text-muted-foreground">
                        {estimate.confidence_level} confidence · {estimate.data_coverage_pct}% coverage
                      </span>
                    </span>
                    <span className="flex items-center gap-2 font-semibold tabular-nums">
                      <CurrencyValue amount={estimate.scenarios.expected.total_project_cost} currency={estimate.currency} />
                      <ArrowUpRight className="h-4 w-4 text-muted-foreground" />
                    </span>
                  </Link>
                ))
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Recent quotations</CardTitle>
            <CardDescription>{quotations.length} uploaded quotation{quotations.length === 1 ? "" : "s"}</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {quotations.length === 0 ? (
              <EmptyState
                title="No quotations yet"
                description="Upload a vendor quotation to compare its scope and terms."
                primaryAction={{ label: "Upload quotation", onClick: () => router.push(`/projects/${projectId}/quotations/upload`) }}
                className="min-h-40"
              />
            ) : (
              [...quotations]
                .sort((a, b) => Date.parse(b.created_at) - Date.parse(a.created_at))
                .slice(0, 4)
                .map((quotation) => (
                  <Link key={quotation.id} href={`/projects/${projectId}/quotations/${quotation.id}`} className="flex items-center justify-between gap-3 rounded-md border p-3 transition-colors hover:bg-accent">
                    <span className="min-w-0">
                      <span className="block truncate font-medium">{quotation.vendor_name}</span>
                      <span className="text-xs text-muted-foreground">{formatDate(quotation.created_at)} · {quotation.status}</span>
                    </span>
                    {quotation.quoted_amount !== null && (
                      <span className="shrink-0 font-semibold tabular-nums">
                        <CurrencyValue amount={quotation.quoted_amount} currency={quotation.currency} />
                      </span>
                    )}
                  </Link>
                ))
            )}
          </CardContent>
        </Card>
      </section>

      <section className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Recent activity</CardTitle>
            <CardDescription>Latest estimates, quotations, and reports for this project.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {activity.length === 0 ? (
              <EmptyState title="No activity yet" description="Generated estimates, uploaded quotations, and reports will appear here." className="min-h-40" />
            ) : activity.map((item) => (
              <Link key={item.id} href={item.href} className="flex items-center justify-between gap-3 rounded-md border p-3 hover:bg-accent">
                <span>
                  <span className="block font-medium">{item.title}</span>
                  <span className="text-xs text-muted-foreground">{item.detail} · {formatDate(item.createdAt)}</span>
                </span>
                <ArrowUpRight className="h-4 w-4 shrink-0 text-muted-foreground" />
              </Link>
            ))}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Similar projects</CardTitle>
            <CardDescription>Organization-scoped projects with similar requirements.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {similarProjects.length === 0 ? (
              <EmptyState title="No similar projects found" description="Similar project references appear when matching project data is available." className="min-h-40" />
            ) : similarProjects.slice(0, 5).map((similar) => (
              <div key={similar.project_id} className="flex items-center justify-between gap-3 rounded-md border p-3">
                <div className="min-w-0">
                  <Link href={`/projects/${similar.project_id}`} className="font-medium hover:underline">{similar.name}</Link>
                  <p className="truncate text-xs text-muted-foreground">
                    {similar.category} · similarity score {similar.similarity_score.toFixed(2)}
                  </p>
                </div>
                {similar.estimate_id && similar.expected_cost !== null && (
                  <Link href={`/estimates/${similar.estimate_id}`} className="shrink-0 font-semibold tabular-nums hover:underline">
                    <CurrencyValue amount={similar.expected_cost} currency={similar.currency} />
                  </Link>
                )}
              </div>
            ))}
          </CardContent>
        </Card>
      </section>
    </div>
  );
}
