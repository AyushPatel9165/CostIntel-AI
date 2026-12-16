"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { AlertTriangle, ArrowLeft } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState, ErrorBanner, TableSkeleton } from "@/components/ui/states";
import { fetchProjectRisks } from "@/lib/api";
import type { RiskFinding } from "@/types/quotation";

type SeverityFilter = "all" | RiskFinding["severity"];

function severityClass(severity: RiskFinding["severity"]) {
  if (severity === "high") return "border-red-200 bg-red-50 text-red-800";
  if (severity === "medium") return "border-amber-200 bg-amber-50 text-amber-900";
  return "border-emerald-200 bg-emerald-50 text-emerald-800";
}

export default function ProjectRisksPage() {
  const { id: projectId } = useParams<{ id: string }>();
  const router = useRouter();
  const [risks, setRisks] = useState<RiskFinding[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<unknown>(null);
  const [severity, setSeverity] = useState<SeverityFilter>("all");
  const [findingType, setFindingType] = useState("all");

  const loadRisks = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setRisks(await fetchProjectRisks(projectId));
    } catch (loadError) {
      setError(loadError);
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  useEffect(() => {
    void loadRisks();
  }, [loadRisks]);

  const findingTypes = useMemo(
    () => Array.from(new Set(risks.map((risk) => risk.finding_type))).sort(),
    [risks],
  );
  const visibleRisks = useMemo(
    () => risks.filter((risk) =>
      (severity === "all" || risk.severity === severity)
      && (findingType === "all" || risk.finding_type === findingType),
    ),
    [findingType, risks, severity],
  );

  return (
    <div className="mx-auto max-w-5xl space-y-6 px-6 py-8">
      <header className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <Button variant="ghost" size="sm" asChild>
            <Link href={`/projects/${projectId}`}>
              <ArrowLeft className="h-4 w-4" />
              Back to project
            </Link>
          </Button>
          <h1 className="mt-2 text-2xl font-semibold">Project risk analysis</h1>
          <p className="text-sm text-muted-foreground">Review quotation and scope findings with their evidence and suggested vendor questions.</p>
        </div>
        <Button variant="outline" onClick={() => void loadRisks()} disabled={loading}>Refresh findings</Button>
      </header>

      {error !== null && <ErrorBanner error={error} onRetry={() => void loadRisks()} />}

      <Card>
        <CardHeader>
          <CardTitle>Findings {loading ? "" : `(${visibleRisks.length}${visibleRisks.length !== risks.length ? ` of ${risks.length}` : ""})`}</CardTitle>
          <CardDescription>Filter findings by severity and finding type. Evidence and confidence are shown for each item.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-5">
          <div className="flex flex-wrap items-end gap-3">
            <div className="space-y-1.5">
              <label htmlFor="risk-severity" className="text-sm font-medium">Severity</label>
              <select id="risk-severity" value={severity} onChange={(event) => setSeverity(event.target.value as SeverityFilter)} className="h-10 min-w-40 rounded-md border border-input bg-card px-3 text-sm">
                <option value="all">All severities</option>
                <option value="high">High</option>
                <option value="medium">Medium</option>
                <option value="low">Low</option>
              </select>
            </div>
            <div className="space-y-1.5">
              <label htmlFor="risk-type" className="text-sm font-medium">Finding type</label>
              <select id="risk-type" value={findingType} onChange={(event) => setFindingType(event.target.value)} className="h-10 min-w-48 rounded-md border border-input bg-card px-3 text-sm">
                <option value="all">All finding types</option>
                {findingTypes.map((type) => <option key={type} value={type}>{type.replace(/_/g, " ")}</option>)}
              </select>
            </div>
            {(severity !== "all" || findingType !== "all") && (
              <Button variant="ghost" size="sm" onClick={() => { setSeverity("all"); setFindingType("all"); }}>
                Clear filters
              </Button>
            )}
          </div>

          {loading ? (
            <TableSkeleton rows={5} columns={3} />
          ) : error !== null && risks.length === 0 ? (
            <p className="text-sm text-muted-foreground">Risk findings are unavailable until the request succeeds. Retry using the alert above.</p>
          ) : risks.length === 0 ? (
            <EmptyState
              icon={<AlertTriangle className="h-5 w-5" />}
              title="No risk findings yet"
              description="Project findings appear after quotations are uploaded and compared with an independent estimate."
              primaryAction={{ label: "Add quotation", onClick: () => router.push(`/projects/${projectId}/quotations/upload`) }}
            />
          ) : visibleRisks.length === 0 ? (
            <EmptyState
              title="No findings match these filters"
              description="Change or clear the selected severity and finding type to view other findings."
              primaryAction={{ label: "Clear filters", onClick: () => { setSeverity("all"); setFindingType("all"); } }}
            />
          ) : (
            <div className="space-y-3">
              {visibleRisks.map((risk) => (
                <article key={risk.id} className="rounded-lg border border-border bg-card p-4">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div className="flex items-start gap-3">
                      <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-amber-600" />
                      <div>
                        <h2 className="font-semibold">{risk.title}</h2>
                        <p className="mt-1 text-sm text-muted-foreground">{risk.explanation}</p>
                      </div>
                    </div>
                    <div className="flex flex-wrap items-center gap-2 text-xs">
                      <span className={`rounded-full border px-2.5 py-1 font-medium uppercase ${severityClass(risk.severity)}`}>{risk.severity}</span>
                      <span className="rounded-full bg-muted px-2.5 py-1">{risk.finding_type.replace(/_/g, " ")}</span>
                      <span className="rounded-full bg-muted px-2.5 py-1">{risk.confidence} confidence</span>
                    </div>
                  </div>
                  <div className="mt-4 grid gap-3 md:grid-cols-2">
                    <div className="rounded-md bg-muted/50 p-3">
                      <h3 className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">Evidence</h3>
                      {Object.keys(risk.evidence).length === 0 ? (
                        <p className="mt-1 text-sm text-muted-foreground">No evidence details supplied.</p>
                      ) : (
                        <dl className="mt-2 space-y-1.5 text-sm">
                          {Object.entries(risk.evidence).map(([key, value]) => (
                            <div key={key} className="grid gap-1 sm:grid-cols-[9rem_1fr]">
                              <dt className="font-medium">{key.replace(/_/g, " ")}</dt>
                              <dd className="break-words text-muted-foreground">
                                {typeof value === "string" || typeof value === "number" || typeof value === "boolean" ? String(value) : JSON.stringify(value)}
                              </dd>
                            </div>
                          ))}
                        </dl>
                      )}
                    </div>
                    <div className="flex flex-col justify-between gap-3 rounded-md border border-blue-200 bg-blue-50 p-3 text-sm text-blue-950">
                      <div>
                        <h3 className="text-xs font-semibold uppercase tracking-wide">Suggested vendor question</h3>
                        <p className="mt-1">{risk.suggested_question || "No question supplied."}</p>
                      </div>
                      <Link className="text-xs font-medium underline" href={`/projects/${projectId}/quotations/${risk.quotation_id}`}>
                        Open related quotation
                      </Link>
                    </div>
                  </div>
                  <p className="mt-3 text-xs text-muted-foreground">
                    Finding recorded {Number.isNaN(Date.parse(risk.created_at)) ? "at an unknown time" : new Date(risk.created_at).toLocaleString()}
                  </p>
                </article>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
