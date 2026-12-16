"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import {
  AlertTriangle,
  ArrowLeft,
  Download,
  FileSpreadsheet,
  FileText,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState, ErrorBanner, InlineAlert, TableSkeleton } from "@/components/ui/states";
import {
  downloadProjectReport,
  fetchProject,
  fetchProjectReports,
  generateProjectReport,
} from "@/lib/api";
import type { Project } from "@/types/auth";
import type { ProjectReportItem } from "@/types/phase10";

function safeFilename(value: string) {
  const cleaned = value
    .replace(/[<>:"/\\|?*\x00-\x1F]/g, "-")
    .replace(/\s+/g, "-")
    .replace(/-+/g, "-")
    .replace(/^[.\s-]+|[.\s-]+$/g, "")
    .slice(0, 140);
  return cleaned || "project-report";
}

function formatCreatedAt(value: string) {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "Unknown date" : date.toLocaleString();
}

export default function ProjectReportsPage() {
  const { id: projectId } = useParams<{ id: string }>();
  const [project, setProject] = useState<Project | null>(null);
  const [reports, setReports] = useState<ProjectReportItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState<"pdf" | "excel" | null>(null);
  const [downloadingReportId, setDownloadingReportId] = useState<string | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [loadedProject, loadedReports] = await Promise.all([
        fetchProject(projectId),
        fetchProjectReports(projectId),
      ]);
      setProject(loadedProject);
      setReports(loadedReports);
    } catch (loadError) {
      setError(loadError);
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  async function handleGenerate(format: "pdf" | "excel") {
    if (generating) return;
    setGenerating(format);
    setError(null);
    setNotice(null);
    try {
      const report = await generateProjectReport(projectId, format);
      await loadAll();
      setNotice(`${report.title} generated successfully.`);
    } catch (generationError) {
      setError(generationError);
    } finally {
      setGenerating(null);
    }
  }

  async function handleDownload(report: ProjectReportItem) {
    if (downloadingReportId) return;
    setError(null);
    setNotice(null);
    setDownloadingReportId(report.id);
    try {
      const extension = report.report_format === "xlsx" ? "xlsx" : "pdf";
      const filename = safeFilename(`${project?.name || "project"}-${report.title}-${report.id}`) + `.${extension}`;
      await downloadProjectReport(report.id, filename);
      setNotice(`${report.title} download started.`);
    } catch (downloadError) {
      setError(downloadError);
    } finally {
      setDownloadingReportId(null);
    }
  }

  const hasDemoReports = reports.some((report) => report.uses_demo_data);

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
          <h1 className="mt-2 text-2xl font-semibold">Project reports{project ? ` · ${project.name}` : ""}</h1>
          <p className="text-sm text-muted-foreground">Generate and download PDF or Excel reports from saved project data.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button onClick={() => void handleGenerate("pdf")} disabled={generating !== null || loading}>
            <FileText className="h-4 w-4" />
            {generating === "pdf" ? "Generating PDF..." : "Generate PDF"}
          </Button>
          <Button variant="outline" onClick={() => void handleGenerate("excel")} disabled={generating !== null || loading}>
            <FileSpreadsheet className="h-4 w-4" />
            {generating === "excel" ? "Generating Excel..." : "Generate Excel"}
          </Button>
        </div>
      </header>

      {error !== null && <ErrorBanner error={error} onRetry={() => void loadAll()} />}
      {notice && <InlineAlert status="success" title="Done">{notice}</InlineAlert>}
      {generating && (
        <InlineAlert status="info" title={`Generating ${generating === "pdf" ? "PDF" : "Excel"} report`}>
          Report generation is in progress. This page will refresh the report list when it completes.
        </InlineAlert>
      )}
      {downloadingReportId && (
        <InlineAlert status="info" title="Preparing download">
          The report file is being fetched. Your browser download should start shortly.
        </InlineAlert>
      )}

      {hasDemoReports && (
        <div className="flex items-start gap-2.5 rounded-md border border-amber-300 bg-amber-50 p-4 text-sm text-amber-900">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
          <div>
            <div className="font-semibold">Demo data included</div>
            <p className="text-xs">One or more reports use demo or unverified rates. Check each report&apos;s indicator before sharing it.</p>
          </div>
        </div>
      )}

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Report contents</CardTitle>
          <CardDescription>Reports are generated from saved project records and may indicate demo data where applicable.</CardDescription>
        </CardHeader>
        <CardContent className="grid gap-2 text-sm text-muted-foreground sm:grid-cols-2 md:grid-cols-4">
          <span>Project overview and requirements</span>
          <span>Scope breakdown and WBS effort</span>
          <span>Team and technology stack</span>
          <span>Cost scenarios and breakdown</span>
          <span>Maintenance costs</span>
          <span>Regional benchmark rates</span>
          <span>Company comparison</span>
          <span>Quotation analysis, risks, and sources</span>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Generated reports {loading ? "" : `(${reports.length})`}</CardTitle>
          <CardDescription>Format, file size, confidence, demo-data flag, and creation time are shown for each saved report.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          {loading ? (
            <TableSkeleton rows={4} columns={5} />
          ) : reports.length === 0 ? (
            <EmptyState
              title="No reports generated"
              description="Generate a PDF report or Excel workbook for this project. The new file will appear here when the request completes."
              primaryAction={{ label: generating === "pdf" ? "Generating PDF..." : "Generate PDF", onClick: () => void handleGenerate("pdf") }}
              secondaryAction={{ label: generating === "excel" ? "Generating Excel..." : "Generate Excel", onClick: () => void handleGenerate("excel") }}
            />
          ) : (
            reports.map((report) => (
              <article key={report.id} className="flex flex-wrap items-center justify-between gap-4 rounded-md border border-border p-4">
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="rounded bg-foreground px-2 py-0.5 text-[10px] font-semibold uppercase text-background">
                      {report.report_format === "xlsx" ? "Excel" : "PDF"}
                    </span>
                    <h2 className="font-medium">{report.title}</h2>
                    {report.uses_demo_data && (
                      <span className="inline-flex items-center gap-1 rounded bg-amber-100 px-2 py-0.5 text-[10px] font-semibold text-amber-900">
                        <AlertTriangle className="h-3 w-3" />
                        Demo data
                      </span>
                    )}
                  </div>
                  <dl className="mt-2 flex flex-wrap gap-x-5 gap-y-1 text-xs text-muted-foreground">
                    <div><dt className="inline">Size: </dt><dd className="inline">{(report.file_size_bytes / 1024).toFixed(1)} KB</dd></div>
                    <div><dt className="inline">Confidence: </dt><dd className="inline">{report.confidence_level}</dd></div>
                    <div><dt className="inline">Created: </dt><dd className="inline">{formatCreatedAt(report.created_at)}</dd></div>
                  </dl>
                </div>
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  disabled={downloadingReportId !== null || generating !== null}
                  onClick={() => void handleDownload(report)}
                >
                  <Download className="h-4 w-4" />
                  {downloadingReportId === report.id ? "Preparing..." : "Download"}
                </Button>
              </article>
            ))
          )}
        </CardContent>
      </Card>
    </div>
  );
}
