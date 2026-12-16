"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { AlertTriangle, ArrowLeft, CheckCircle2, Info } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { fetchEstimate } from "@/lib/api";
import type { CostEstimate, ScenarioBreakdown } from "@/types/estimate";

function formatCurrency(amount: number, currency: string): string {
  return new Intl.NumberFormat(currency === "INR" ? "en-IN" : "en-US", {
    style: "currency",
    currency,
    maximumFractionDigits: 0,
  }).format(amount);
}

export default function EstimateResultsPage() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const [estimate, setEstimate] = useState<CostEstimate | null>(null);
  const [activeScenario, setActiveScenario] = useState<"minimum" | "expected" | "premium">(
    "expected"
  );
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function load() {
      try {
        const data = await fetchEstimate(params.id);
        setEstimate(data);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load estimate");
      } finally {
        setLoading(false);
      }
    }
    load();
  }, [params.id, router]);

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50 text-sm text-slate-600">
        Loading cost calculation...
      </div>
    );
  }

  if (error || !estimate) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center gap-4 bg-slate-50">
        <p className="text-sm text-red-700">{error || "Estimate not found"}</p>
        <Button variant="outline" asChild>
          <Link href="/dashboard">Return to dashboard</Link>
        </Button>
      </div>
    );
  }

  const sc: ScenarioBreakdown = estimate.scenarios[activeScenario];
  const chartData = (["minimum", "expected", "premium"] as const).map((key) => {
    const s = estimate.scenarios[key];
    return {
      name: key.charAt(0).toUpperCase() + key.slice(1),
      Development: s.development_cost,
      "QA + PM + Deploy": s.qa_and_testing + s.project_management + s.deployment,
      "Infra & Licenses": s.infrastructure_setup + s.software_licenses + s.third_party_services,
      Contingency: s.contingency,
      Taxes: s.applicable_taxes,
    };
  });

  return (
    <div className="min-h-screen bg-slate-50 py-8">
      <div className="mx-auto max-w-6xl space-y-6 px-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex flex-wrap items-center gap-2 sm:gap-3">
            <Button variant="ghost" size="sm" asChild>
              <Link href="/dashboard">
                <ArrowLeft className="h-4 w-4" />
                Dashboard
              </Link>
            </Button>
            <div>
              <h1 className="text-xl font-semibold text-slate-900">
                Deterministic Cost Estimate
              </h1>
              <p className="text-xs text-slate-500">
                {estimate.city ? `${estimate.city}, ${estimate.region}` : estimate.region} ·{" "}
                {estimate.rate_type} · {estimate.currency} · Engine {estimate.engine_version}
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2 sm:gap-3">
            {(estimate.is_partial || estimate.missing_rates_count > 0) && (
              <span className="inline-flex items-center gap-1 rounded-md border border-red-300 bg-red-50 px-2.5 py-1 text-xs font-semibold uppercase text-red-800">
                Partial Estimate
              </span>
            )}
            <span className="inline-flex items-center gap-1.5 rounded-md border border-slate-200 bg-white px-3 py-1 text-xs font-medium text-slate-700">
              <CheckCircle2 className="h-3.5 w-3.5 text-slate-600" />
              Confidence: <strong className="uppercase">{estimate.confidence_level}</strong> (
              {estimate.data_coverage_pct}% coverage)
            </span>
            <Button variant="outline" size="sm" asChild>
              <Link href={`/estimates/${estimate.id}/breakdown`}>Detailed Breakdown</Link>
            </Button>
            <Button size="sm" asChild>
              <Link href="/projects/new">New Estimate</Link>
            </Button>
          </div>
        </div>

        {(estimate.uses_demo_rates ||
          Object.values(estimate.component_sourcing || {}).some((v) => v === "DEMO") ||
          estimate.warnings.length > 0) && (
          <div className="rounded-md border border-amber-300 bg-amber-50 p-4 text-sm text-amber-900">
            <div className="flex items-start gap-2.5">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
              <div className="space-y-1">
                <div className="font-semibold">
                  {estimate.uses_demo_rates ? "DEMO - UNVERIFIED Rates Notice" : "Calculation Warnings"}
                </div>
                <ul className="list-disc space-y-1 pl-4 text-xs">
                  {estimate.warnings.map((w, idx) => (
                    <li key={idx}>{w}</li>
                  ))}
                </ul>
              </div>
            </div>
          </div>
        )}

        {(estimate.rate_type === "employee" || estimate.rate_type_notice) && (
          <div className="flex items-start gap-2.5 rounded-md border border-slate-300 bg-slate-100 p-3.5 text-xs text-slate-800">
            <Info className="mt-0.5 h-4 w-4 shrink-0 text-slate-600" />
            <span>
              <strong>Rate Type Notice:</strong>{" "}
              {estimate.rate_type_notice ||
                "Employee cost (annual salary converted via documented benefits, overhead, and utilization) — agency billing rate nahi."}
            </span>
          </div>
        )}

        {(estimate.is_partial || estimate.missing_rates_count > 0) && (
          <div className="rounded-md border border-red-300 bg-red-50 p-4 text-sm text-red-900">
            <div className="flex items-start gap-2.5">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-red-700" />
              <div className="space-y-1">
                <div className="font-semibold">
                  PARTIAL ESTIMATE — Missing Role Rates (Unavailable, Not Priced at 0.00/hr)
                </div>
                <p className="text-xs">
                  Totals below exclude{" "}
                  {(estimate.missing_roles && estimate.missing_roles.length > 0
                    ? estimate.missing_roles.join(", ")
                    : `${estimate.missing_rates_count} missing role(s)`)}
                  . Those roles are marked unavailable rather than guessed or priced at 0.
                </p>
              </div>
            </div>
          </div>
        )}

        {estimate.component_sourcing && (
          <div className="flex flex-wrap items-center gap-2 rounded-md border border-slate-200 bg-white px-4 py-3 text-xs">
            <span className="font-medium text-slate-700">Component Sourcing:</span>
            {Object.entries(estimate.component_sourcing).map(([comp, status]) => (
              <span
                key={comp}
                className={
                  status === "DEMO"
                    ? "rounded border border-amber-300 bg-amber-50 px-2 py-0.5 font-medium text-amber-900"
                    : status === "unavailable"
                      ? "rounded border border-red-200 bg-red-50 px-2 py-0.5 font-medium text-red-800"
                      : status === "assumption"
                        ? "rounded border border-slate-300 bg-slate-100 px-2 py-0.5 font-medium text-slate-800"
                        : status === "partially sourced"
                          ? "rounded border border-sky-300 bg-sky-50 px-2 py-0.5 font-medium text-sky-900"
                          : "rounded border border-emerald-200 bg-emerald-50 px-2 py-0.5 font-medium text-emerald-800"
                }
              >
                {comp}: {status}
              </span>
            ))}
          </div>
        )}

        <div className="grid gap-4 md:grid-cols-3">
          {(["minimum", "expected", "premium"] as const).map((key) => {
            const item = estimate.scenarios[key];
            const selected = activeScenario === key;
            return (
              <Card
                key={key}
                className={selected ? "border-slate-900 ring-1 ring-slate-900" : "cursor-pointer"}
                onClick={() => setActiveScenario(key)}
              >
                <CardHeader className="pb-2">
                  <CardDescription className="uppercase tracking-wide">
                    {key === "expected" ? "Expected / Fair Market" : key} Scenario
                  </CardDescription>
                  <CardTitle className="text-2xl">
                    {formatCurrency(item.total_project_cost, estimate.currency)}
                  </CardTitle>
                  {(estimate.is_partial || estimate.missing_rates_count > 0) && (
                    <span className="text-[11px] font-semibold text-red-700">
                      Partial total (excludes unavailable roles)
                    </span>
                  )}
                </CardHeader>
                <CardContent className="space-y-1 text-xs text-slate-600">
                  <div>
                    Dev: {formatCurrency(item.development_cost, estimate.currency)} ({item.total_hours} hrs)
                  </div>
                  <div>Timeline: ~{item.timeline_weeks} weeks</div>
                  <div>
                    Monthly Ops: {formatCurrency(item.recurring_monthly_cost, estimate.currency)} / mo
                  </div>
                  <div>
                    Annual Cost: {formatCurrency(item.annual_cost, estimate.currency)} / yr
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>

        <Card>
          <CardHeader>
            <CardTitle>Scenario Cost Component Comparison</CardTitle>
            <CardDescription>
              Deterministic breakdown across Minimum, Expected, and Premium tiers ({estimate.currency})
            </CardDescription>
          </CardHeader>
          <CardContent className="h-80">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="name" />
                <YAxis />
                <Tooltip />
                <Legend />
                <Bar dataKey="Development" stackId="a" fill="#0f172a" />
                <Bar dataKey="QA + PM + Deploy" stackId="a" fill="#334155" />
                <Bar dataKey="Infra & Licenses" stackId="a" fill="#64748b" />
                <Bar dataKey="Contingency" stackId="a" fill="#94a3b8" />
                <Bar dataKey="Taxes" stackId="a" fill="#cbd5e1" />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        <div className="grid gap-6 lg:grid-cols-2">
          <Card>
            <CardHeader>
              <CardTitle className="capitalize">{activeScenario} Scenario Assumptions</CardTitle>
              <CardDescription>Explicit rules & parameters applied to this tier</CardDescription>
            </CardHeader>
            <CardContent className="space-y-2 text-sm text-slate-700">
              {sc.assumptions.map((a, idx) => (
                <div key={idx} className="flex items-start gap-2">
                  <Info className="mt-0.5 h-4 w-4 shrink-0 text-slate-500" />
                  <span>{a}</span>
                </div>
              ))}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="capitalize">{activeScenario} Formula Summary</CardTitle>
              <CardDescription>Section 3.4 deterministic formula line items</CardDescription>
            </CardHeader>
            <CardContent className="space-y-1.5 text-sm">
              <div className="flex justify-between">
                <span className="text-slate-600">Development Cost</span>
                <span className="font-medium">{formatCurrency(sc.development_cost, estimate.currency)}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-600">Infrastructure Setup + Licenses + 3rd-Party</span>
                <span className="font-medium">
                  {formatCurrency(
                    sc.infrastructure_setup + sc.software_licenses + sc.third_party_services,
                    estimate.currency
                  )}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-600">QA + Project Management + Deployment</span>
                <span className="font-medium">
                  {formatCurrency(
                    sc.qa_and_testing + sc.project_management + sc.deployment,
                    estimate.currency
                  )}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-600">Contingency</span>
                <span className="font-medium">{formatCurrency(sc.contingency, estimate.currency)}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-600">Applicable Taxes</span>
                <span className="font-medium">{formatCurrency(sc.applicable_taxes, estimate.currency)}</span>
              </div>
              <div className="flex justify-between border-t pt-2 font-semibold text-slate-900">
                <span>Total Project Cost</span>
                <span>{formatCurrency(sc.total_project_cost, estimate.currency)}</span>
              </div>
            </CardContent>
          </Card>
        </div>

        <Card>
          <CardHeader>
            <CardTitle className="capitalize">Work Breakdown Structure ({activeScenario})</CardTitle>
            <CardDescription>
              Task-level hours × regional hourly rate from database pricing tables
            </CardDescription>
          </CardHeader>
          <CardContent className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b text-xs uppercase text-slate-500">
                  <th className="py-2 pr-4">Task</th>
                  <th className="py-2 pr-4">Role</th>
                  <th className="py-2 pr-4 text-right">Hours</th>
                  <th className="py-2 pr-4 text-right">Rate</th>
                  <th className="py-2 pr-4">Source</th>
                  <th className="py-2 text-right">Line Cost</th>
                </tr>
              </thead>
              <tbody className="divide-y">
                {sc.wbs_tasks.map((task, idx) => (
                  <tr key={idx}>
                    <td className="py-2.5 pr-4 font-medium text-slate-900">{task.title}</td>
                    <td className="py-2.5 pr-4 text-slate-600">{task.role_name}</td>
                    <td className="py-2.5 pr-4 text-right">{task.scenario_hours}</td>
                    <td className="py-2.5 pr-4 text-right">
                      {task.rate_missing || task.hourly_rate === null ? (
                        <span className="font-medium text-red-700">Unavailable</span>
                      ) : (
                        formatCurrency(task.hourly_rate, estimate.currency)
                      )}
                    </td>
                    <td className="py-2.5 pr-4 text-xs text-slate-500">{task.rate_source}</td>
                    <td className="py-2.5 text-right font-medium">
                      {task.rate_missing || task.line_cost === null ? (
                        <span className="text-red-700">Unavailable</span>
                      ) : (
                        formatCurrency(task.line_cost, estimate.currency)
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Configuration & Multiplier Justifications</CardTitle>
            <CardDescription>
              Every percentage and multiplier is stored in estimation_config with an explicit justification
            </CardDescription>
          </CardHeader>
          <CardContent className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b text-xs uppercase text-slate-500">
                  <th className="py-2 pr-4">Config Key</th>
                  <th className="py-2 pr-4">Value</th>
                  <th className="py-2 pr-4">Unit</th>
                  <th className="py-2">Justification</th>
                </tr>
              </thead>
              <tbody className="divide-y">
                {Object.entries(estimate.config_snapshot).map(([key, cfg]) => (
                  <tr key={key}>
                    <td className="py-2 pr-4 font-mono text-xs text-slate-800">{key}</td>
                    <td className="py-2 pr-4 font-medium">{cfg.value}</td>
                    <td className="py-2 pr-4 text-xs text-slate-500">{cfg.unit}</td>
                    <td className="py-2 text-slate-600">{cfg.justification}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
