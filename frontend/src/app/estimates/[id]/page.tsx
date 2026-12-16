"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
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
import { CurrencyValue } from "@/components/ui/formatted-value";
import { CardGridSkeleton, EmptyState, ErrorBanner } from "@/components/ui/states";
import { fetchEstimate } from "@/lib/api";
import type { CostEstimate, ScenarioBreakdown } from "@/types/estimate";

export default function EstimateResultsPage() {
  const params = useParams<{ id: string }>();
  const [estimate, setEstimate] = useState<CostEstimate | null>(null);
  const [activeScenario, setActiveScenario] = useState<"minimum" | "expected" | "premium">(
    "expected"
  );
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<unknown>(null);

  useEffect(() => {
    async function load() {
      try {
        const data = await fetchEstimate(params.id);
        setEstimate(data);
      } catch (err) {
        setError(err);
      } finally {
        setLoading(false);
      }
    }
    load();
  }, [params.id]);

  if (loading) {
    return (
      <div className="mx-auto max-w-7xl space-y-6 px-6 py-8">
        <div className="h-8 w-64 animate-pulse rounded bg-muted" />
        <CardGridSkeleton cards={4} />
      </div>
    );
  }

  if (error || !estimate) {
    return (
      <div className="mx-auto max-w-3xl px-6 py-16">
        <ErrorBanner error={error || new Error("Estimate not found")} />
      </div>
    );
  }

  const sc: ScenarioBreakdown = estimate.scenarios[activeScenario];
  const partial =
    estimate.is_partial === true ||
    estimate.missing_rates_count > 0 ||
    estimate.estimate_status?.toLowerCase() === "partial";
  const estimateStatus = partial ? "partial" : estimate.estimate_status || "complete";
  const comparisonRows: Array<{
    label: string;
    key: keyof ScenarioBreakdown;
    currency: boolean;
  }> = [
    { label: "Total project cost", key: "total_project_cost", currency: true },
    { label: "Development cost", key: "development_cost", currency: true },
    { label: "Development hours", key: "total_hours", currency: false },
    { label: "Timeline (weeks)", key: "timeline_weeks", currency: false },
    { label: "Monthly recurring", key: "recurring_monthly_cost", currency: true },
    { label: "Annual cost", key: "annual_cost", currency: true },
  ];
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
    <div className="py-8">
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
            <span className={`inline-flex items-center gap-1 rounded-md border px-2.5 py-1 text-xs font-semibold uppercase ${partial ? "border-red-300 bg-red-50 text-red-800" : "border-emerald-200 bg-emerald-50 text-emerald-800"}`}>
                {estimateStatus}
              </span>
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
                {estimate.warnings.length === 0 && estimate.uses_demo_rates && (
                  <p className="text-xs">One or more components use demo/unverified rates.</p>
                )}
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

        {partial && (
          <div className="rounded-md border border-red-300 bg-red-50 p-4 text-sm text-red-900">
            <div className="flex items-start gap-2.5">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-red-700" />
              <div className="space-y-1">
                <div className="font-semibold">
                  PARTIAL ESTIMATE — Missing Role Rates (Unavailable, Not Priced at 0.00/hr)
                </div>
                <p className="text-xs">
                  Totals below exclude{" "}
                  {estimate.missing_roles && estimate.missing_roles.length > 0
                    ? `${estimate.missing_roles.join(", ")} (${estimate.missing_rates_count} missing rate${estimate.missing_rates_count === 1 ? "" : "s"})`
                    : `${estimate.missing_rates_count} missing role rate(s)}`}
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
                className={selected ? "border-slate-900 ring-1 ring-slate-900" : ""}
                onClick={() => setActiveScenario(key)}
                role="button"
                tabIndex={0}
                aria-pressed={selected}
                onKeyDown={(event) => {
                  if (event.key === "Enter" || event.key === " ") setActiveScenario(key);
                }}
              >
                <CardHeader className="pb-2">
                  <CardDescription className="uppercase tracking-wide">
                    {key === "expected" ? "Expected / Fair Market" : key} Scenario
                  </CardDescription>
                  <CardTitle className="text-2xl">
                    <CurrencyValue amount={item.total_project_cost} currency={estimate.currency} />
                  </CardTitle>
                  {partial && (
                    <span className="text-[11px] font-semibold text-red-700">
                      Partial total (excludes unavailable roles)
                    </span>
                  )}
                  {(estimate.uses_demo_rates ||
                    Object.values(estimate.component_sourcing || {}).some((v) => v === "DEMO")) && (
                    <span className="text-[11px] font-semibold text-amber-800">
                      Includes DEMO / unverified rates
                    </span>
                  )}
                </CardHeader>
                <CardContent className="space-y-1 text-xs text-slate-600">
                  <div>
                    Dev: <CurrencyValue amount={item.development_cost} currency={estimate.currency} /> ({item.total_hours} hrs)
                  </div>
                  <div>Timeline: ~{item.timeline_weeks} weeks</div>
                  <div>
                    Monthly Ops: <CurrencyValue amount={item.recurring_monthly_cost} currency={estimate.currency} /> / mo
                  </div>
                  <div>
                    Annual Cost: <CurrencyValue amount={item.annual_cost} currency={estimate.currency} /> / yr
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>

        <Card>
          <CardHeader>
            <CardTitle>Compare scenarios</CardTitle>
            <CardDescription>
              Compare total, development, timeline, and recurring costs across all three scenarios.
            </CardDescription>
          </CardHeader>
          <CardContent className="overflow-x-auto">
            <table className="w-full min-w-[640px] text-left text-sm">
              <thead>
                <tr className="border-b text-xs uppercase text-muted-foreground">
                  <th className="py-2 pr-4">Metric</th>
                  {(["minimum", "expected", "premium"] as const).map((scenario) => (
                    <th key={scenario} className="py-2 pr-4 text-right capitalize">{scenario}</th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y">
                {comparisonRows.map(({ label, key, currency }) => (
                  <tr key={key}>
                    <th className="py-2 pr-4 font-medium">{label}</th>
                    {(["minimum", "expected", "premium"] as const).map((scenario) => {
                      const value = estimate.scenarios[scenario][key];
                      return (
                        <td key={scenario} className="py-2 pr-4 text-right tabular-nums">
                          {currency
                            ? <CurrencyValue amount={Number(value)} currency={estimate.currency} />
                            : `${Number(value).toLocaleString()}${key === "total_hours" ? " hrs" : ""}`}
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </CardContent>
        </Card>

        <div className="grid gap-4 md:grid-cols-2">
          <Card className="min-w-0">
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-semibold text-slate-900">
                Data Coverage &amp; How to Complete
              </CardTitle>
              <CardDescription className="text-xs">
                Coverage: <strong>{estimate.data_coverage_pct}%</strong> · Confidence:{" "}
                <strong className="uppercase">{estimate.confidence_level}</strong>
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-1.5 text-xs text-slate-700">
              {estimate.missing_roles && estimate.missing_roles.length > 0 ? (
                <p className="text-red-800">
                  <strong>Missing role rates:</strong> {estimate.missing_roles.join(", ")} (excluded
                  from total).
                </p>
              ) : (
                <p>All required WBS roles have rates in the selected market.</p>
              )}
              {estimate.uses_demo_rates && (
                <p className="text-amber-800">
                  <strong>DEMO components:</strong>{" "}
                  {Object.entries(estimate.component_sourcing || {})
                    .filter(([, v]) => v === "DEMO")
                    .map(([k]) => k)
                    .join(", ") || "rates"}{" "}
                  currently use placeholder DEMO figures.
                </p>
              )}
              <p className="text-slate-600">
                <strong>How to fill gaps:</strong> Collect anonymized vendor quotes using the
                standard brief and upload them under{" "}
                <Link
                  href={`/projects/${estimate.project_id}/quotations/upload`}
                  className="font-medium text-slate-900 underline"
                >
                  Quotation Upload
                </Link>
                ,                 or review rates in{" "}
                <Link href="/benchmarks" className="font-medium text-slate-900 underline">
                  Benchmarks
                </Link>
                .
              </p>
            </CardContent>
          </Card>

          <Card className="min-w-0">
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-semibold text-slate-900">
                Rate Basis: Employee Cost vs Agency Billing Rate
              </CardTitle>
              <CardDescription className="text-xs">
                Selected rate type: <strong className="uppercase">{estimate.rate_type}</strong>
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-1.5 text-xs text-slate-700">
              {estimate.rate_type === "employee" ? (
                <p>
                  This estimate reflects <strong>internal employee cost</strong> (productive hourly
                  cost derived from annual salary, benefits, overhead, and utilization) —{" "}
                  <strong>not</strong> an external agency billing rate. Agency quotes typically
                  include vendor margin, account management, and sales overhead.
                </p>
              ) : (
                <p>
                  This estimate uses <strong>{estimate.rate_type} billing rates</strong> (external
                  market/vendor billing structure), which differs from internal employee salary
                  cost. Compare against employee benchmarks in{" "}
                  <Link href="/benchmarks" className="font-medium text-slate-900 underline">
                    Market Benchmarks
                  </Link>
                  .
                </p>
              )}
            </CardContent>
          </Card>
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
              {sc.assumptions.length === 0 ? (
                <EmptyState title="No assumptions recorded" description="No scenario assumptions were returned for this estimate." className="min-h-36" />
              ) : sc.assumptions.map((a, idx) => (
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
              <div className="flex justify-between tabular-nums">
                <span className="text-slate-600">Development Cost</span>
                <span className="font-medium"><CurrencyValue amount={sc.development_cost} currency={estimate.currency} /></span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-600">Infrastructure Setup + Licenses + 3rd-Party</span>
                <span className="font-medium">
                  <CurrencyValue amount={sc.infrastructure_setup + sc.software_licenses + sc.third_party_services} currency={estimate.currency} />
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-600">QA + Project Management + Deployment</span>
                <span className="font-medium">
                  <CurrencyValue amount={sc.qa_and_testing + sc.project_management + sc.deployment} currency={estimate.currency} />
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-600">Contingency</span>
                <span className="font-medium"><CurrencyValue amount={sc.contingency} currency={estimate.currency} /></span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-600">Applicable Taxes</span>
                <span className="font-medium"><CurrencyValue amount={sc.applicable_taxes} currency={estimate.currency} /></span>
              </div>
              <div className="flex justify-between border-t pt-2 font-semibold text-slate-900">
                <span>Total Project Cost</span>
                <span><CurrencyValue amount={sc.total_project_cost} currency={estimate.currency} /></span>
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
                        <CurrencyValue amount={task.hourly_rate} currency={estimate.currency} />
                      )}
                    </td>
                    <td className="py-2.5 pr-4 text-xs text-slate-500">{task.rate_source}</td>
                    <td className="py-2.5 text-right font-medium">
                      {task.rate_missing || task.line_cost === null ? (
                        <span className="text-red-700">Unavailable</span>
                      ) : (
                        <CurrencyValue amount={task.line_cost} currency={estimate.currency} />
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
