"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import {
  AlertTriangle,
  ArrowLeft,
  Download,
  FileSpreadsheet,
  FileText,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import {
  downloadProjectReport,
  fetchProject,
  fetchProjectReports,
  generateProjectReport,
} from "@/lib/api";
import type { Project } from "@/types/auth";
import type { ProjectReportItem } from "@/types/phase10";

export default function ProjectReportsPage() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const projectId = params.id;

  const [project, setProject] = useState<Project | null>(null);
  const [reports, setReports] = useState<ProjectReportItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState<"pdf" | "excel" | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [p, r] = await Promise.all([
        fetchProject(projectId),
        fetchProjectReports(projectId),
      ]);
      setProject(p);
      setReports(r);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load project reports");
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  useEffect(() => {
    loadAll();
  }, [loadAll, router]);

  async function handleGenerate(format: "pdf" | "excel") {
    setGenerating(format);
    setError(null);
    try {
      await generateProjectReport(projectId, format);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to generate report");
    } finally {
      setGenerating(null);
    }
  }

  async function handleDownload(report: ProjectReportItem) {
    setError(null);
    try {
      const ext = report.report_format;
      await downloadProjectReport(report.id, `${project?.name || "report"}-${report.id}.${ext}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Download failed");
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <div className="mx-auto max-w-5xl space-y-6 px-6 py-8">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <Button variant="outline" size="sm" asChild>
              <Link href="/projects">
                <ArrowLeft className="h-4 w-4" />
                Saved Projects
              </Link>
            </Button>
            <div>
              <h1 className="text-2xl font-semibold text-slate-950">
                Project Reports {project ? `— ${project.name}` : ""}
              </h1>
              <p className="text-sm text-slate-600">
                Export audit-ready PDF & Excel reports from persisted estimates, WBS, benchmarks,
                and quotation findings.
              </p>
            </div>
          </div>

          <div className="flex gap-2">
            <Button
              onClick={() => handleGenerate("pdf")}
              disabled={generating !== null || loading}
            >
              <FileText className="h-4 w-4" />
              {generating === "pdf" ? "Generating PDF..." : "Generate PDF"}
            </Button>
            <Button
              variant="outline"
              onClick={() => handleGenerate("excel")}
              disabled={generating !== null || loading}
            >
              <FileSpreadsheet className="h-4 w-4" />
              {generating === "excel" ? "Generating Excel..." : "Generate Excel"}
            </Button>
          </div>
        </div>

        {error && (
          <div className="rounded-md border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
            {error}
          </div>
        )}

        {reports.some((r) => r.uses_demo_data) && (
          <div className="flex items-start gap-2.5 rounded-md border border-amber-300 bg-amber-50 p-4 text-sm text-amber-900">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
            <div>
              <div className="font-semibold">DEMO - UNVERIFIED Rates Notice</div>
              <p className="text-xs">
                One or more generated reports below use placeholder DEMO rates because verified
                sourced rates were unavailable for those roles/regions.
              </p>
            </div>
          </div>
        )}

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Included Report Sections</CardTitle>
            <CardDescription>
              Every generated PDF and Excel workbook pulls directly from your organization&apos;s
              saved DB records (zero newly invented numbers).
            </CardDescription>
          </CardHeader>
          <CardContent className="grid gap-2 text-xs text-slate-600 sm:grid-cols-2 md:grid-cols-4">
            <span>• Project overview & requirements</span>
            <span>• Scope breakdown & WBS effort</span>
            <span>• Team & technology stack</span>
            <span>• 3-scenario cost breakdown</span>
            <span>• Monthly & annual maintenance</span>
            <span>• Regional benchmark rates</span>
            <span>• Company comparison summary</span>
            <span>• Quotation analysis, risks & sources</span>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Generated Reports ({reports.length})</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {loading ? (
              <p className="text-sm text-slate-500">Loading reports...</p>
            ) : reports.length === 0 ? (
              <p className="text-sm text-slate-500">
                No reports generated yet. Click Generate PDF or Generate Excel above.
              </p>
            ) : (
              reports.map((rep) => (
                <div
                  key={rep.id}
                  className="flex flex-wrap items-center justify-between gap-3 rounded-md border border-slate-200 p-4"
                >
                  <div>
                    <div className="flex items-center gap-2 font-medium text-slate-900">
                      <span className="rounded bg-slate-900 px-2 py-0.5 text-[10px] font-semibold uppercase text-white">
                        {rep.report_format}
                      </span>
                      <span>{rep.title}</span>
                      {rep.uses_demo_data && (
                        <span className="inline-flex items-center gap-1 rounded bg-amber-100 px-2 py-0.5 text-[10px] font-semibold text-amber-800">
                          <AlertTriangle className="h-3 w-3" />
                          DEMO WARNING
                        </span>
                      )}
                    </div>
                    <div className="mt-1 text-xs text-slate-500">
                      Confidence: {rep.confidence_level} · Size:{" "}
                      {(rep.file_size_bytes / 1024).toFixed(1)} KB · Created:{" "}
                      {new Date(rep.created_at).toLocaleString()}
                    </div>
                  </div>
                  <Button variant="outline" size="sm" onClick={() => handleDownload(rep)}>
                    <Download className="h-4 w-4" />
                    Download
                  </Button>
                </div>
              ))
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
