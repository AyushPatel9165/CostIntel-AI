"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowLeft, Database, ExternalLink, Search } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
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

const INDIA_CITIES = [
  "",
  "Bengaluru",
  "Mumbai",
  "Delhi NCR",
  "Hyderabad",
  "Pune",
  "Chennai",
  "Indore",
  "Ahmedabad",
  "Jaipur",
  "Kolkata",
  "Other cities",
];

export default function MarketBenchmarkExplorerPage() {
  const router = useRouter();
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
  const [error, setError] = useState<string | null>(null);

  async function loadRates() {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchBenchmarkRates({
        region: region || undefined,
        city: city || undefined,
        role_code: roleCode || undefined,
        rate_type: rateType || undefined,
        currency: currency || undefined,
        include_demo: includeDemo,
      });
      setRates(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load benchmarks");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    fetchBenchmarkRoles()
      .then(setRoles)
      .catch(() => {});
    fetchLlmPricing()
      .then(setLlmPricing)
      .catch(() => {});
    loadRates();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [router]);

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
                <select
                  value={city}
                  onChange={(e) => setCity(e.target.value)}
                  className="flex h-10 w-full rounded-md border border-input bg-card px-3 py-2 text-sm"
                >
                  {INDIA_CITIES.map((c) => (
                    <option key={c} value={c}>
                      {c || "All cities"}
                    </option>
                  ))}
                </select>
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
              <Button size="sm" onClick={loadRates} disabled={loading}>
                <Search className="h-4 w-4" />
                {loading ? "Loading..." : "Apply Filters"}
              </Button>
            </div>
          </CardContent>
        </Card>

        {error && (
          <div className="rounded-md border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
            {error}
          </div>
        )}

        <Card>
          <CardHeader>
            <CardTitle>Benchmark Rates ({rates.length})</CardTitle>
          </CardHeader>
          <CardContent className="overflow-x-auto">
            {rates.length === 0 ? (
              <p className="py-8 text-center text-sm text-slate-500">
                No rates match the selected filters. Import verified CSV datasets via Admin Data Manager.
              </p>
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
                      <td className="py-2.5 pr-4 capitalize text-slate-600">{r.rate_type}</td>
                      <td className="py-2.5 pr-4 text-right font-medium">
                        {r.hourly_rate} {r.currency}/hr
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
            {llmPricing.length === 0 ? (
              <p className="text-sm text-slate-500">No LLM pricing records imported yet.</p>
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
