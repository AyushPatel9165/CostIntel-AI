"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { ArrowLeft, Database, ExternalLink, Search } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState, ErrorBanner, TableSkeleton } from "@/components/ui/states";
import { Label } from "@/components/ui/label";
import { fetchBenchmarkRates, fetchBenchmarkRoles, fetchLlmPricing, type LlmPricingRecord } from "@/lib/api";
import type { RegionalRateRecord, RoleOption } from "@/types/pricing";

const REGIONS = [
  "",
  "India",
  "United States",
  "United Kingdom",
  "Europe",
  "UAE",
  "Canada",
  "Australia",
  "Global",
];

export default function MarketBenchmarkExplorerPage() {
  const [roles, setRoles] = useState<RoleOption[]>([]);
  const [rates, setRates] = useState<RegionalRateRecord[]>([]);
  const [llmPricing, setLlmPricing] = useState<LlmPricingRecord[]>([]);
  const [region, setRegion] = useState("India");
  const [city, setCity] = useState("");
  const [roleCode, setRoleCode] = useState("");
  const [rateType, setRateType] = useState("");
  const [currency, setCurrency] = useState("");
  const [includeDemo, setIncludeDemo] = useState(true);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<unknown>(null);
  const [rolesError, setRolesError] = useState<unknown>(null);
  const [llmPricingError, setLlmPricingError] = useState<unknown>(null);

  const loadRates = useCallback(async (filters: {
    region: string;
    city: string;
    roleCode: string;
    rateType: string;
    currency: string;
    includeDemo: boolean;
  }) => {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchBenchmarkRates({
        region: filters.region || undefined,
        city: filters.city || undefined,
        role_code: filters.roleCode || undefined,
        rate_type: filters.rateType || undefined,
        currency: filters.currency || undefined,
        include_demo: filters.includeDemo,
      });
      setRates(data);
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchBenchmarkRoles()
      .then(setRoles)
      .catch(setRolesError);
    fetchLlmPricing()
      .then(setLlmPricing)
      .catch(setLlmPricingError);
    void loadRates({
      region: "India",
      city: "",
      roleCode: "",
      rateType: "",
      currency: "",
      includeDemo: true,
    });
  }, [loadRates]);

  function applyFilters() {
    void loadRates({ region, city, roleCode, rateType, currency, includeDemo });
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
              <h1 className="text-xl font-semibold text-slate-900">Market Benchmark Explorer</h1>
              <p className="text-xs text-slate-500">
                Inspect regional developer rates, engagement models, verification status, and source provenance.
              </p>
            </div>
          </div>

          <Button variant="outline" size="sm" asChild>
            <Link href="/admin">
              <Database className="h-4 w-4" />
              Admin Data Manager
            </Link>
          </Button>
        </div>

        <Card>
          <CardHeader>
            <CardTitle>Filter Benchmarks</CardTitle>
            <CardDescription>
              Employee salaries and agency billing rates are tracked separately with currency and provenance labels.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid gap-4 md:grid-cols-5">
              <div className="space-y-1.5">
                <Label>Region</Label>
                <select
                  value={region}
                  onChange={(e) => setRegion(e.target.value)}
                  className="flex h-10 w-full rounded-md border border-input bg-card px-3 py-2 text-sm"
                >
                  {REGIONS.map((r) => (
                    <option key={r} value={r}>
                      {r || "All regions"}
                    </option>
                  ))}
                </select>
              </div>

              <div className="space-y-1.5">
                <Label>City</Label>
                <input
                  value={city}
                  onChange={(e) => setCity(e.target.value)}
                  placeholder="Any city"
                  className="flex h-10 w-full rounded-md border border-input bg-card px-3 py-2 text-sm"
                  aria-label="City filter"
                />
              </div>

              <div className="space-y-1.5">
                <Label>Role</Label>
                <select
                  value={roleCode}
                  onChange={(e) => setRoleCode(e.target.value)}
                  className="flex h-10 w-full rounded-md border border-input bg-card px-3 py-2 text-sm"
                >
                  <option value="">All roles</option>
                  {roles.map((r) => (
                    <option key={r.code} value={r.code}>
                      {r.name}
                    </option>
                  ))}
                </select>
              </div>

              <div className="space-y-1.5">
                <Label>Rate Type</Label>
                <select
                  value={rateType}
                  onChange={(e) => setRateType(e.target.value)}
                  className="flex h-10 w-full rounded-md border border-input bg-card px-3 py-2 text-sm"
                >
                  <option value="">All types</option>
                  <option value="employee">Employee (Annual -&gt; Productive Hourly)</option>
                  <option value="freelancer">Freelancer</option>
                  <option value="agency">Agency</option>
                  <option value="consulting">Consulting</option>
                  <option value="enterprise">Enterprise</option>
                </select>
              </div>

              <div className="space-y-1.5">
                <Label>Currency</Label>
                <select
                  value={currency}
                  onChange={(e) => setCurrency(e.target.value)}
                  className="flex h-10 w-full rounded-md border border-input bg-card px-3 py-2 text-sm"
                >
                  <option value="">All currencies</option>
                  {["INR", "USD", "GBP", "EUR", "AED", "CAD", "AUD"].map((c) => (
                    <option key={c} value={c}>
                      {c}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div className="flex flex-wrap items-center justify-between gap-4">
              <label className="flex items-center gap-2 text-sm text-slate-700">
                <input
                  type="checkbox"
                  checked={includeDemo}
                  onChange={(e) => setIncludeDemo(e.target.checked)}
                />
                Include DEMO - UNVERIFIED placeholder rates
              </label>
              <Button size="sm" onClick={applyFilters} disabled={loading}>
                <Search className="h-4 w-4" />
                {loading ? "Loading..." : "Apply Filters"}
              </Button>
            </div>
          </CardContent>
        </Card>

        {error !== null && <ErrorBanner error={error} onRetry={applyFilters} />}
        {rolesError !== null && <ErrorBanner error={rolesError} />}
        {llmPricingError !== null && <ErrorBanner error={llmPricingError} />}

        <Card>
          <CardHeader>
            <CardTitle>Benchmark Rates ({rates.length})</CardTitle>
          </CardHeader>
          <CardContent className="overflow-x-auto">
            {loading ? (
              <TableSkeleton rows={5} columns={7} />
            ) : rates.length === 0 ? (
              <EmptyState title="No regional rates found" description="No rates match the selected filters. Adjust the filters or check available benchmark data." />
            ) : (
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="border-b text-xs uppercase text-slate-500">
                    <th className="py-2 pr-4">Role</th>
                    <th className="py-2 pr-4">Location</th>
                    <th className="py-2 pr-4">Type</th>
                    <th className="py-2 pr-4 text-right">Hourly Rate</th>
                    <th className="py-2 pr-4">Source</th>
                    <th className="py-2 pr-4">Verification</th>
                    <th className="py-2">Effective</th>
                  </tr>
                </thead>
                <tbody className="divide-y">
                  {rates.map((r) => (
                    <tr key={r.id}>
                      <td className="py-2.5 pr-4 font-medium text-slate-900">{r.role_name}</td>
                      <td className="py-2.5 pr-4 text-slate-600">
                        {r.city ? `${r.city}, ${r.region}` : r.region}
                      </td>
                      <td className="py-2.5 pr-4 text-slate-600">
                        <span className="capitalize">{r.rate_type}</span>
                        <span className="block text-xs text-muted-foreground">{r.unit}</span>
                      </td>
                      <td className="py-2.5 pr-4 text-right font-medium">
                        <span className="block">{r.currency} {r.hourly_rate}/{r.unit}</span>
                        {r.rate_type === "employee" && r.annual_salary != null && (
                          <span className="block text-xs font-normal text-muted-foreground">
                            Annual salary: {r.currency} {r.annual_salary}
                          </span>
                        )}
                      </td>
                      <td className="py-2.5 pr-4 text-xs text-slate-600">
                        {r.source_url ? (
                          <a
                            href={r.source_url}
                            target="_blank"
                            rel="noreferrer"
                            className="inline-flex items-center gap-1 underline"
                          >
                            {r.source_name}
                            <ExternalLink className="h-3 w-3" />
                          </a>
                        ) : (
                          r.source_name
                        )}
                        {r.source_name.toLowerCase().includes("stack overflow") && (
                          <div className="mt-0.5 text-[11px] text-slate-500">
                            License: ODbL v1.0 (Attribution: Stack Overflow)
                          </div>
                        )}
                      </td>
                      <td className="py-2.5 pr-4">
                        <span
                          className={`inline-block rounded px-2 py-0.5 text-xs font-medium ${
                            r.is_demo
                              ? "bg-amber-100 text-amber-800"
                              : r.verification_status === "verified"
                                ? "bg-emerald-100 text-emerald-800"
                                : "bg-slate-100 text-slate-700"
                          }`}
                        >
                          {r.is_demo ? "DEMO" : r.verification_status}
                        </span>
                      </td>
                      <td className="py-2.5 text-xs text-slate-500">{r.effective_date}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">LLM API Pricing ({llmPricing.length} models)</CardTitle>
            <CardDescription>
              Per-1M token pricing from official provider pages. Unverified rows are clearly marked.
            </CardDescription>
          </CardHeader>
          <CardContent className="overflow-x-auto">
            {llmPricingError !== null ? (
              <p className="text-sm text-muted-foreground">LLM pricing is unavailable. Use the error above to retry or check access.</p>
            ) : llmPricing.length === 0 ? (
              <EmptyState title="No LLM pricing records" description="No model pricing records were returned by the existing pricing endpoint." className="min-h-36" />
            ) : (
              <table className="w-full text-left text-sm">
                <thead className="border-b border-slate-200 text-xs uppercase text-slate-500">
                  <tr>
                    <th className="py-2 pr-4">Provider</th>
                    <th className="py-2 pr-4">Model</th>
                    <th className="py-2 pr-4">Input / 1M</th>
                    <th className="py-2 pr-4">Output / 1M</th>
                    <th className="py-2 pr-4">Source</th>
                    <th className="py-2 pr-4">Status</th>
                    <th className="py-2">Collected</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {llmPricing.map((m) => (
                    <tr key={m.id}>
                      <td className="py-2.5 pr-4 font-medium text-slate-900">{m.provider}</td>
                      <td className="py-2.5 pr-4 text-slate-700">{m.model_name}</td>
                      <td className="py-2.5 pr-4">
                        {m.currency} {m.input_price_per_1m_tokens}
                      </td>
                      <td className="py-2.5 pr-4">
                        {m.currency} {m.output_price_per_1m_tokens}
                      </td>
                      <td className="py-2.5 pr-4 text-xs text-slate-600">
                        <a
                          href={m.source_url}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1 underline"
                        >
                          {m.source_name}
                          <ExternalLink className="h-3 w-3" />
                        </a>
                      </td>
                      <td className="py-2.5 pr-4">
                        <span
                          className={`inline-block rounded px-2 py-0.5 text-xs font-medium ${
                            m.verification_status === "verified"
                              ? "bg-emerald-100 text-emerald-800"
                              : m.verification_status === "unverified"
                                ? "bg-red-100 text-red-800"
                                : "bg-amber-100 text-amber-800"
                          }`}
                        >
                          {m.verification_status}
                        </span>
                      </td>
                      <td className="py-2.5 text-xs text-slate-500">{m.collection_date}</td>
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
