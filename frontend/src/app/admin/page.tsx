"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowLeft, RotateCcw, Upload } from "lucide-react";
import { AdminGovernanceTabs } from "@/components/AdminGovernanceTabs";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  fetchDatasets,
  fetchExchangeRates,
  fetchImportBatches,
  fetchPricingSources,
  fetchRefreshStatus,
  fetchVendorQuoteStaging,
  reviewVendorQuoteStaging,
  rollbackImportBatch,
  triggerCloudRefresh,
  triggerEcbRefresh,
  uploadCsvImport,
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

export default function AdminDataPage() {
  const router = useRouter();
  const [sources, setSources] = useState<PricingSource[]>([]);
  const [datasets, setDatasets] = useState<DatasetInventoryRecord[]>([]);
  const [fxRates, setFxRates] = useState<ExchangeRateRecord[]>([]);
  const [batches, setBatches] = useState<ImportBatchRecord[]>([]);
  const [stagingRows, setStagingRows] = useState<VendorQuoteStagingRecord[]>([]);
  const [stagingMsg, setStagingMsg] = useState<string | null>(null);
  const [refreshStatus, setRefreshStatus] = useState<RefreshStatusRecord | null>(null);
  const [templateType, setTemplateType] = useState("agency_rates");
  const [dryRun, setDryRun] = useState(true);
  const [expectedCurrency, setExpectedCurrency] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [lastBatch, setLastBatch] = useState<ImportBatchRecord | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);

  async function loadAll() {
    setLoading(true);
    setError(null);
    try {
      const [s, d, f, b, vq, rs] = await Promise.all([
        fetchPricingSources(),
        fetchDatasets(),
        fetchExchangeRates(),
        fetchImportBatches(),
        fetchVendorQuoteStaging().catch(() => []),
        fetchRefreshStatus().catch(() => null),
      ]);
      setSources(s);
      setDatasets(d);
      setFxRates(f);
      setBatches(b);
      setStagingRows(vq);
      setRefreshStatus(rs);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Admin access required or failed to load data"
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadAll();
  }, [router]);

  async function handleImport(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!file) return;
    setUploading(true);
    setError(null);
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
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "CSV import failed");
    } finally {
      setUploading(false);
    }
  }

  async function handleRollback(batchId: string) {
    setError(null);
    try {
      await rollbackImportBatch(batchId);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Rollback failed");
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

        {error && (
          <div className="rounded-md border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
            {error}
          </div>
        )}

        <AdminGovernanceTabs />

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
                onClick={async () => {
                  await triggerEcbRefresh();
                  await loadAll();
                }}
              >
                Refresh ECB FX
              </Button>
              <Button
                size="sm"
                variant="outline"
                onClick={async () => {
                  await triggerCloudRefresh();
                  await loadAll();
                }}
              >
                Refresh Cloud Prices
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
                              onClick={async () => {
                                const res = await reviewVendorQuoteStaging([row.id], "approve");
                                setStagingMsg(JSON.stringify(res.buckets));
                                await loadAll();
                              }}
                            >
                              Approve
                            </Button>
                            <Button
                              size="sm"
                              variant="ghost"
                              onClick={async () => {
                                await reviewVendorQuoteStaging([row.id], "reject");
                                await loadAll();
                              }}
                            >
                              Reject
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
              <p className="text-sm text-slate-500">Loading...</p>
            ) : batches.length === 0 ? (
              <p className="text-sm text-slate-500">No CSV import batches yet.</p>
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
                      <td className="py-2 pr-4 uppercase text-xs font-medium">{b.status}</td>
                      <td className="py-2 pr-4">
                        {b.valid_rows} / {b.total_rows}
                      </td>
                      <td className="py-2 text-right">
                        {b.status === "committed" && (
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => handleRollback(b.id)}
                          >
                            <RotateCcw className="h-3.5 w-3.5" />
                            Rollback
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
