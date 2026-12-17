"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowLeft, RotateCcw, Upload } from "lucide-react";
import { AdminGovernanceTabs } from "@/components/AdminGovernanceTabs";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { EmptyState, ErrorBanner, TableSkeleton } from "@/components/ui/states";
import {
  fetchCollectorStatuses,
  fetchChatTelemetrySummary,
  fetchDatasets,
  fetchExchangeRates,
  fetchImportBatches,
  fetchPricingSources,
  fetchRefreshStatus,
  fetchVendorQuoteStaging,
  rollbackCompanyImportBatch,
  reviewVendorQuoteStaging,
  rollbackImportBatch,
  runAdminCollector,
  triggerCloudRefresh,
  triggerEcbRefresh,
  uploadCompanyCsv,
  uploadCsvImport,
  type CollectorStatusRecord,
  type ChatTelemetrySummary,
  type RefreshStatusRecord,
  type VendorQuoteStagingRecord,
} from "@/lib/api";
import type {
  DatasetInventoryRecord,
  ExchangeRateRecord,
  ImportBatchRecord,
  PricingSource,
} from "@/types/pricing";

const TEMPLATES = [
  "salary_benchmarks",
  "freelancer_rates",
  "agency_rates",
  "cloud_pricing",
  "llm_api_pricing",
  "exchange_rates",
];

const COLLECTOR_SOURCE_LINKS: Record<string, Array<{ label: string; href: string }>> = {
  ecb_exchange_rates: [
    { label: "ECB daily XML", href: "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml" },
  ],
  azure_retail_prices: [
    {
      label: "Azure Retail Prices API",
      href: "https://learn.microsoft.com/en-us/rest/api/cost-management/retail-prices/azure-retail-prices",
    },
  ],
  aws_price_list: [
    {
      label: "AWS Price List API",
      href: "https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/using-ppslong.html",
    },
  ],
  gcp_billing: [
    {
      label: "Cloud Billing Catalog API",
      href: "https://cloud.google.com/billing/docs/reference/rest/v1/services.skus/list",
    },
  ],
  llm_pricing: [
    { label: "Gemini", href: "https://ai.google.dev/gemini-api/docs/pricing" },
    { label: "OpenAI", href: "https://openai.com/api/pricing/" },
    { label: "Anthropic", href: "https://www.anthropic.com/pricing" },
  ],
};

export default function AdminDataPage() {
  const [sources, setSources] = useState<PricingSource[]>([]);
  const [datasets, setDatasets] = useState<DatasetInventoryRecord[]>([]);
  const [fxRates, setFxRates] = useState<ExchangeRateRecord[]>([]);
  const [batches, setBatches] = useState<ImportBatchRecord[]>([]);
  const [stagingRows, setStagingRows] = useState<VendorQuoteStagingRecord[]>([]);
  const [stagingMsg, setStagingMsg] = useState<string | null>(null);
  const [refreshStatus, setRefreshStatus] = useState<RefreshStatusRecord | null>(null);
  const [collectors, setCollectors] = useState<CollectorStatusRecord[]>([]);
  const [chatTelemetry, setChatTelemetry] = useState<ChatTelemetrySummary | null>(null);
  const [collectorRunning, setCollectorRunning] = useState<string | null>(null);
  const [templateType, setTemplateType] = useState("agency_rates");
  const [dryRun, setDryRun] = useState(true);
  const [companyTemplate, setCompanyTemplate] = useState("companies");
  const [companyDryRun, setCompanyDryRun] = useState(true);
  const [companyFile, setCompanyFile] = useState<File | null>(null);
  const [expectedCurrency, setExpectedCurrency] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [lastBatch, setLastBatch] = useState<ImportBatchRecord | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [companyUploading, setCompanyUploading] = useState(false);
  const [stagingDryRun, setStagingDryRun] = useState(true);
  const [acting, setActing] = useState<string | null>(null);
  const [statusError, setStatusError] = useState<unknown>(null);
  const [notice, setNotice] = useState<string | null>(null);

  async function loadAll() {
    setLoading(true);
    setError(null);
    setStatusError(null);
    try {
      const results = await Promise.allSettled([
        fetchPricingSources(),
        fetchDatasets(),
        fetchExchangeRates(),
        fetchImportBatches(),
        fetchVendorQuoteStaging(),
        fetchRefreshStatus(),
        fetchCollectorStatuses(),
        fetchChatTelemetrySummary(),
      ]);
      const coreError = results.slice(0, 4).find((result) => result.status === "rejected");
      if (coreError && coreError.status === "rejected") throw coreError.reason;
      if (results[0].status === "fulfilled") setSources(results[0].value);
      if (results[1].status === "fulfilled") setDatasets(results[1].value);
      if (results[2].status === "fulfilled") setFxRates(results[2].value);
      if (results[3].status === "fulfilled") setBatches(results[3].value);
      if (results[4].status === "fulfilled") setStagingRows(results[4].value);
      if (results[5].status === "fulfilled") setRefreshStatus(results[5].value);
      if (results[6].status === "fulfilled") setCollectors(results[6].value);
      if (results[7].status === "fulfilled") setChatTelemetry(results[7].value);
      const optionalErrors = results.slice(4).filter((result) => result.status === "rejected");
      if (optionalErrors.length > 0) setStatusError(optionalErrors[0].status === "rejected" ? optionalErrors[0].reason : null);
    } catch (loadError) {
      setError(loadError);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadAll();
  }, []);

  async function handleImport(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!file) return;
    setUploading(true);
    setError(null);
    setNotice(null);
    try {
      const fd = new FormData();
      fd.append("template_type", templateType);
      fd.append("dry_run", String(dryRun));
      if (expectedCurrency.trim()) {
        fd.append("expected_currency", expectedCurrency.trim().toUpperCase());
      }
      fd.append("file", file);
      const res = await uploadCsvImport(fd);
      setLastBatch(res);
      setNotice(`Pricing import completed with status ${res.status}.`);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "CSV import failed");
    } finally {
      setUploading(false);
    }
  }

  async function handleCompanyImport(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!companyFile) return;
    setCompanyUploading(true);
    setError(null);
    setNotice(null);
    try {
      const fd = new FormData();
      fd.append("template_type", companyTemplate);
      fd.append("dry_run", String(companyDryRun));
      fd.append("file", companyFile);
      const batch = await uploadCompanyCsv(fd);
      setLastBatch(batch);
      setCompanyFile(null);
      setNotice(`Company CSV import completed with status ${batch.status}.`);
      await loadAll();
    } catch (importError) {
      setError(importError instanceof Error ? importError.message : "Company CSV import failed.");
    } finally {
      setCompanyUploading(false);
    }
  }

  async function handleRollback(batchId: string) {
    setActing(batchId);
    setError(null);
    try {
      await rollbackImportBatch(batchId);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Rollback failed");
    } finally {
      setActing(null);
    }
  }

  async function handleCompanyRollback(batchId: string) {
    setActing(batchId);
    setError(null);
    try {
      await rollbackCompanyImportBatch(batchId);
      await loadAll();
    } catch (rollbackError) {
      setError(rollbackError instanceof Error ? rollbackError.message : "Company import rollback failed");
    } finally {
      setActing(null);
    }
  }

  async function handleRefresh(kind: "ecb" | "cloud") {
    setActing(kind);
    setError(null);
    try {
      await (kind === "ecb" ? triggerEcbRefresh() : triggerCloudRefresh());
      setNotice(`${kind === "ecb" ? "ECB exchange rate" : "Cloud pricing"} refresh completed.`);
      await loadAll();
    } catch (refreshError) {
      setError(refreshError instanceof Error ? refreshError.message : "Data refresh failed");
    } finally {
      setActing(null);
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 py-8">
      <div className="mx-auto max-w-6xl space-y-6 px-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <Button variant="ghost" size="sm" asChild>
              <Link href="/dashboard">
                <ArrowLeft className="h-4 w-4" />
                Dashboard
              </Link>
            </Button>
            <div>
              <h1 className="text-xl font-semibold text-slate-900">
                Admin Dashboard & Data Management
              </h1>
              <p className="text-xs text-slate-500">
                Organization users, audit logs, data freshness, source verification, and CSV pricing imports.
              </p>
            </div>
          </div>

          <div className="flex gap-2">
            <Button variant="outline" size="sm" asChild>
              <Link href="/admin/knowledge">Knowledge Base (RAG)</Link>
            </Button>
            <Button variant="outline" size="sm" asChild>
              <Link href="/benchmarks">Market Benchmark Explorer</Link>
            </Button>
          </div>
        </div>

        {error !== null && <ErrorBanner error={error} />}
        {statusError !== null && <ErrorBanner error={statusError} onRetry={() => void loadAll()} />}
        {notice && <div role="status" className="rounded-md border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-900">{notice}</div>}

        <AdminGovernanceTabs />

        <Card>
          <CardHeader>
            <CardTitle>Chatbot Observability</CardTitle>
            <CardDescription>
              Organization-scoped turn latency, safety guards, fallbacks, and provider-reported Gemini token usage.
            </CardDescription>
          </CardHeader>
          <CardContent>
            {chatTelemetry ? (
              <dl className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                <div>
                  <dt className="text-xs text-muted-foreground">Turns / average latency</dt>
                  <dd className="mt-1 font-semibold tabular-nums">
                    {chatTelemetry.total_turns} / {chatTelemetry.avg_latency_ms.toLocaleString()} ms
                  </dd>
                </div>
                <div>
                  <dt className="text-xs text-muted-foreground">Guard triggers</dt>
                  <dd className="mt-1 font-semibold tabular-nums">{chatTelemetry.guard_trigger_count}</dd>
                </div>
                <div>
                  <dt className="text-xs text-muted-foreground">Fallback / error rate</dt>
                  <dd className="mt-1 font-semibold tabular-nums">
                    {(chatTelemetry.fallback_rate * 100).toFixed(1)}% / {(chatTelemetry.error_rate * 100).toFixed(1)}%
                  </dd>
                </div>
                <div>
                  <dt className="text-xs text-muted-foreground">Gemini tokens (reported)</dt>
                  <dd className="mt-1 font-semibold tabular-nums">
                    {chatTelemetry.token_usage.total_token_count.toLocaleString()}
                  </dd>
                </div>
              </dl>
            ) : (
              <p className="text-sm text-muted-foreground">
                {loading ? "Loading chat telemetry..." : "No chat telemetry is available yet."}
              </p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>CSV Import Pipeline</CardTitle>
            <CardDescription>
              Row-by-row Pydantic validation, currency-mixing protection, original file preservation, dry-run preview, and batch rollback.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleImport} className="space-y-4">
              <div className="grid gap-4 md:grid-cols-3">
                <div className="space-y-1.5">
                  <Label>Template</Label>
                  <select
                    value={templateType}
                    onChange={(e) => setTemplateType(e.target.value)}
                    className="flex h-10 w-full rounded-md border border-input bg-card px-3 py-2 text-sm"
                  >
                    {TEMPLATES.map((t) => (
                      <option key={t} value={t}>
                        {t}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="space-y-1.5">
                  <Label>Expected Currency (optional lock)</Label>
                  <Input
                    value={expectedCurrency}
                    onChange={(e) => setExpectedCurrency(e.target.value)}
                    placeholder="e.g. INR or USD"
                  />
                </div>

                <div className="space-y-1.5">
                  <Label>CSV File</Label>
                  <Input
                    type="file"
                    accept=".csv"
                    required
                    onChange={(e) => setFile(e.target.files?.[0] || null)}
                  />
                </div>
              </div>

              <div className="flex flex-wrap items-center justify-between gap-4">
                <label className="flex items-center gap-2 text-sm text-slate-700">
                  <input
                    type="checkbox"
                    checked={dryRun}
                    onChange={(e) => setDryRun(e.target.checked)}
                  />
                  Dry-run mode (validate only, do not commit rows)
                </label>
                <Button type="submit" disabled={uploading || !file}>
                  <Upload className="h-4 w-4" />
                  {uploading ? "Processing..." : dryRun ? "Run Dry-Run Validation" : "Import CSV"}
                </Button>
              </div>
            </form>

            {lastBatch && (
              <div className="mt-4 rounded-md border bg-slate-50 p-4 text-sm">
                <div className="font-medium text-slate-900">
                  Batch {lastBatch.id.slice(0, 8)} — Status:{" "}
                  <span className="uppercase">{lastBatch.status}</span> ({lastBatch.valid_rows}/
                  {lastBatch.total_rows} valid, {lastBatch.invalid_rows} errors)
                </div>
                {lastBatch.row_errors.length > 0 && (
                  <ul className="mt-2 list-disc space-y-1 pl-5 text-xs text-red-700">
                    {lastBatch.row_errors.slice(0, 10).map((err, idx) => (
                      <li key={idx}>
                        Row {err.row_number} [{err.field}]: {err.error}
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Company and vendor intelligence CSV import</CardTitle>
            <CardDescription>
              Validate or import company profiles, services, portfolio case studies, or public reviews. Company templates preserve row-level validation and batch rollback.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleCompanyImport} className="space-y-4">
              <div className="grid gap-4 md:grid-cols-3">
                <div className="space-y-1.5">
                  <Label htmlFor="company-template">Company template</Label>
                  <select id="company-template" value={companyTemplate} onChange={(event) => setCompanyTemplate(event.target.value)} className="flex h-10 w-full rounded-md border border-input bg-card px-3 text-sm">
                    {["companies", "company_services", "company_portfolio", "company_reviews"].map((template) => <option key={template} value={template}>{template}</option>)}
                  </select>
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="company-csv">CSV file</Label>
                  <Input id="company-csv" type="file" accept=".csv" required onChange={(event) => setCompanyFile(event.target.files?.[0] || null)} />
                </div>
                <div className="flex items-end">
                  <label className="flex items-center gap-2 text-sm">
                    <input type="checkbox" checked={companyDryRun} onChange={(event) => setCompanyDryRun(event.target.checked)} />
                    Dry-run validation only
                  </label>
                </div>
              </div>
              <Button type="submit" disabled={companyUploading || !companyFile}>
                <Upload className="h-4 w-4" />
                {companyUploading ? "Processing..." : companyDryRun ? "Validate company CSV" : "Import company CSV"}
              </Button>
            </form>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Official Data Collectors</CardTitle>
            <CardDescription>
              Policy-checked collectors (robots.txt + 2s rate gap + allowlist only; dry-run by default).
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3 text-sm">
            {collectors.length === 0 ? (
              <div className="text-muted-foreground">No collector runs recorded yet.</div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-border text-muted-foreground">
                      <th className="py-2 pr-3">Collector</th>
                      <th className="py-2 pr-3">Status</th>
                      <th className="py-2 pr-3">Last Run</th>
                      <th className="py-2 pr-3">Rows / Failed</th>
                      <th className="py-2 text-right">Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {collectors.map((c) => (
                      <tr key={c.collector} className="border-b border-border/60">
                        <td className="py-2 pr-3 font-mono font-medium">
                          <div>{c.collector}</div>
                          <div className="mt-1 flex flex-wrap gap-x-2 gap-y-1 font-sans font-normal">
                            {(COLLECTOR_SOURCE_LINKS[c.collector] ?? []).map((source) => (
                              <a
                                key={source.href}
                                href={source.href}
                                target="_blank"
                                rel="noreferrer"
                                className="text-primary underline-offset-2 hover:underline"
                              >
                                {source.label}
                              </a>
                            ))}
                          </div>
                        </td>
                        <td className="py-2 pr-3">
                          {c.status}
                          {c.skipped_reason ? ` (${c.skipped_reason})` : ""}
                        </td>
                        <td className="py-2 pr-3 tabular-nums">
                          {c.last_run_at ? new Date(c.last_run_at).toLocaleString() : "Never"}
                        </td>
                        <td className="py-2 pr-3 tabular-nums">
                          {c.rows_imported} {c.dry_run ? "valid" : "imported"} / {c.rows_failed}
                        </td>
                        <td className="py-2 text-right">
                          <Button
                            type="button"
                            size="sm"
                            variant="outline"
                            disabled={collectorRunning === c.collector}
                            onClick={async () => {
                              setCollectorRunning(c.collector);
                              setError(null);
                              try {
                                const res = await runAdminCollector(c.collector, true);
                                setNotice(
                                  `Collector ${res.collector} (dry-run): ${res.status}, valid=${res.rows_imported}, failed=${res.rows_failed}`
                                );
                                await loadAll();
                              } catch (err) {
                                setError(err);
                              } finally {
                                setCollectorRunning(null);
                              }
                            }}
                          >
                            {collectorRunning === c.collector ? "Running..." : "Run now (Dry Run)"}
                          </Button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Automated Data Refresh Status</CardTitle>
            <CardDescription>
              Live ECB exchange rates and Azure/AWS cloud pricing refresh timestamps.
            </CardDescription>
          </CardHeader>
          <CardContent className="flex flex-wrap items-center justify-between gap-4 text-sm">
            <div className="space-y-1">
              <div>
                <strong>ECB Exchange Rates:</strong> {refreshStatus?.exchange_rates_count ?? 0} rows ·{" "}
                Last updated: {refreshStatus?.exchange_rates_last_updated ?? "Never"}
              </div>
              <div>
                <strong>Cloud Pricing:</strong> {refreshStatus?.cloud_pricing_count ?? 0} rows · Last
                updated: {refreshStatus?.cloud_pricing_last_updated ?? "Never"}
              </div>
            </div>
            <div className="flex gap-2">
              <Button
                size="sm"
                variant="outline"
                disabled={acting !== null || loading}
                onClick={() => void handleRefresh("ecb")}
              >
                {acting === "ecb" ? "Refreshing..." : "Refresh ECB FX"}
              </Button>
              <Button
                size="sm"
                variant="outline"
                disabled={acting !== null || loading}
                onClick={() => void handleRefresh("cloud")}
              >
                {acting === "cloud" ? "Refreshing..." : "Refresh Cloud Prices"}
              </Button>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Vendor Quote-to-Rates Staging Review ({stagingRows.length})</CardTitle>
            <CardDescription>
              Anonymized vendor quotation rates require admin approval and at least 3 distinct
              vendors before publishing to regional benchmarks.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3 overflow-x-auto">
            {stagingMsg && (
              <div className="rounded border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-800">
                {stagingMsg}
              </div>
            )}
            <label className="flex items-center gap-2 text-sm">
              <input type="checkbox" checked={stagingDryRun} onChange={(event) => setStagingDryRun(event.target.checked)} />
              Dry-run vendor quote review (preview publishing without changing benchmark rates)
            </label>
            {stagingRows.length === 0 ? (
              <p className="text-sm text-slate-500">No staged vendor quotation rates yet.</p>
            ) : (
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="border-b text-xs uppercase text-slate-500">
                    <th className="py-2 pr-3">Ref</th>
                    <th className="py-2 pr-3">Role</th>
                    <th className="py-2 pr-3">Location</th>
                    <th className="py-2 pr-3">Rate</th>
                    <th className="py-2 pr-3">Consent</th>
                    <th className="py-2 pr-3">Status</th>
                    <th className="py-2 text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y">
                  {stagingRows.map((row) => (
                    <tr key={row.id}>
                      <td className="py-2 pr-3 font-mono text-xs">{row.quote_reference}</td>
                      <td className="py-2 pr-3">{row.role_code}</td>
                      <td className="py-2 pr-3 text-slate-600">
                        {row.city ? `${row.city}, ${row.region}` : row.region} ({row.rate_type})
                      </td>
                      <td className="py-2 pr-3 font-medium">
                        {row.currency} {row.hourly_rate}/hr
                      </td>
                      <td className="py-2 pr-3 text-xs">{row.consent_flag ? "Yes" : "No"}</td>
                      <td className="py-2 pr-3 text-xs uppercase">{row.review_status}</td>
                      <td className="py-2 text-right">
                        {row.review_status === "pending" && (
                          <div className="inline-flex gap-2">
                            <Button
                              size="sm"
                              variant="outline"
                              disabled={acting !== null}
                              onClick={async () => {
                                setActing(row.id);
                                setError(null);
                                try {
                                  const res = await reviewVendorQuoteStaging([row.id], "approve", stagingDryRun);
                                  setStagingMsg(stagingDryRun
                                    ? `Dry-run approval preview: ${res.updated} rows would be reviewed. Buckets: ${JSON.stringify(res.buckets)}`
                                    : `Approval completed for ${res.updated} rows. Buckets: ${JSON.stringify(res.buckets)}`);
                                  if (!stagingDryRun) await loadAll();
                                } catch (reviewError) {
                                  setError(reviewError instanceof Error ? reviewError.message : "Could not review vendor quote");
                                } finally {
                                  setActing(null);
                                }
                              }}
                            >
                              {acting === row.id ? "Reviewing..." : stagingDryRun ? "Preview approve" : "Approve"}
                            </Button>
                            <Button
                              size="sm"
                              variant="ghost"
                              disabled={acting !== null}
                              onClick={async () => {
                                setActing(row.id);
                                setError(null);
                                try {
                                  const res = await reviewVendorQuoteStaging([row.id], "reject", stagingDryRun);
                                  setStagingMsg(stagingDryRun
                                    ? `Dry-run rejection preview completed for ${res.updated} rows; no records were changed.`
                                    : `Rejection completed for ${res.updated} rows.`);
                                  if (!stagingDryRun) await loadAll();
                                } catch (reviewError) {
                                  setError(reviewError instanceof Error ? reviewError.message : "Could not reject vendor quote");
                                } finally {
                                  setActing(null);
                                }
                              }}
                            >
                              {stagingDryRun ? "Preview reject" : "Reject"}
                            </Button>
                          </div>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Import Batches ({batches.length})</CardTitle>
          </CardHeader>
          <CardContent className="overflow-x-auto">
            {loading ? (
              <TableSkeleton rows={5} columns={5} />
            ) : error !== null && batches.length === 0 ? (
              <p className="text-sm text-muted-foreground">Import batch history is unavailable. Retry using the alert above.</p>
            ) : batches.length === 0 ? (
              <EmptyState title="No CSV imports yet" description="Pricing and company import batches will appear here after validation or import." className="min-h-36" />
            ) : (
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="border-b text-xs uppercase text-slate-500">
                    <th className="py-2 pr-4">File</th>
                    <th className="py-2 pr-4">Template</th>
                    <th className="py-2 pr-4">Status</th>
                    <th className="py-2 pr-4">Valid / Total</th>
                    <th className="py-2 text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y">
                  {batches.map((b) => (
                    <tr key={b.id}>
                      <td className="py-2 pr-4 font-medium">{b.original_filename}</td>
                      <td className="py-2 pr-4 text-slate-600">{b.template_type}</td>
                      <td className="py-2 pr-4 uppercase text-xs font-medium">{b.status}{b.dry_run ? " · dry run" : ""}</td>
                      <td className="py-2 pr-4">
                        {b.valid_rows} / {b.total_rows}
                      </td>
                      <td className="py-2 text-right">
                        {b.status === "committed" && (
                          <Button
                            variant="outline"
                            size="sm"
                            disabled={acting !== null}
                            onClick={() => void (b.template_type === "companies" || b.template_type.startsWith("company_") ? handleCompanyRollback(b.id) : handleRollback(b.id))}
                          >
                            <RotateCcw className="h-3.5 w-3.5" />
                            {acting === b.id ? "Rolling back..." : "Rollback"}
                          </Button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </CardContent>
        </Card>

        <div className="grid gap-6 lg:grid-cols-2">
          <Card>
            <CardHeader>
              <CardTitle>Pricing Sources ({sources.length})</CardTitle>
            </CardHeader>
            <CardContent className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="border-b text-xs uppercase text-slate-500">
                    <th className="py-2 pr-3">Name</th>
                    <th className="py-2 pr-3">Region</th>
                    <th className="py-2 pr-3">Status</th>
                    <th className="py-2">Collected</th>
                  </tr>
                </thead>
                <tbody className="divide-y">
                  {sources.map((s) => (
                    <tr key={s.id}>
                      <td className="py-2 pr-3 font-medium">{s.name}</td>
                      <td className="py-2 pr-3 text-slate-600">{s.region}</td>
                      <td className="py-2 pr-3 text-xs uppercase">
                        {s.is_demo ? "DEMO" : s.verification_status}
                      </td>
                      <td className="py-2 text-xs text-slate-500">{s.collection_date}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Timestamped Exchange Rates ({fxRates.length})</CardTitle>
            </CardHeader>
            <CardContent className="overflow-x-auto">
              {fxRates.length === 0 ? (
                <p className="text-sm text-slate-500">
                  No exchange rates recorded yet. Import via CSV (`exchange_rates` template).
                </p>
              ) : (
                <table className="w-full text-left text-sm">
                  <thead>
                    <tr className="border-b text-xs uppercase text-slate-500">
                      <th className="py-2 pr-3">Pair</th>
                      <th className="py-2 pr-3">Rate</th>
                      <th className="py-2 pr-3">Source</th>
                      <th className="py-2">Timestamp</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y">
                    {fxRates.map((fx) => (
                      <tr key={fx.id}>
                        <td className="py-2 pr-3 font-medium">
                          {fx.base_currency}/{fx.target_currency}
                        </td>
                        <td className="py-2 pr-3">{fx.rate}</td>
                        <td className="py-2 pr-3 text-xs text-slate-600">{fx.source_name}</td>
                        <td className="py-2 text-xs text-slate-500">{fx.rate_timestamp}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </CardContent>
          </Card>
        </div>

        <Card>
          <CardHeader>
            <CardTitle>Dataset Inventory ({datasets.length})</CardTitle>
          </CardHeader>
          <CardContent className="overflow-x-auto">
            {datasets.length === 0 ? (
              <p className="text-sm text-slate-500">
                No datasets registered yet. Datasets are automatically cataloged on CSV import.
              </p>
            ) : (
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="border-b text-xs uppercase text-slate-500">
                    <th className="py-2 pr-4">Dataset</th>
                    <th className="py-2 pr-4">Type</th>
                    <th className="py-2 pr-4">Region / Currency</th>
                    <th className="py-2 pr-4">Records</th>
                    <th className="py-2">Quality</th>
                  </tr>
                </thead>
                <tbody className="divide-y">
                  {datasets.map((ds) => (
                    <tr key={ds.id}>
                      <td className="py-2 pr-4 font-medium">{ds.name}</td>
                      <td className="py-2 pr-4 text-slate-600">{ds.dataset_type}</td>
                      <td className="py-2 pr-4 text-slate-600">
                        {ds.region} ({ds.currency})
                      </td>
                      <td className="py-2 pr-4">{ds.record_count}</td>
                      <td className="py-2 text-xs uppercase">{ds.data_quality_status}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
