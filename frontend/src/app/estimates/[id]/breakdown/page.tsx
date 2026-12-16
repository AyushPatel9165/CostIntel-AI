"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { AlertTriangle, ArrowLeft, Layers } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { CurrencyValue } from "@/components/ui/formatted-value";
import { CardGridSkeleton, ErrorBanner } from "@/components/ui/states";
import { fetchEstimate } from "@/lib/api";
import type { CostEstimate, ScenarioBreakdown } from "@/types/estimate";

export default function DetailedCostBreakdownPage() {
  const params = useParams<{ id: string }>();
  const [estimate, setEstimate] = useState<CostEstimate | null>(null);
  const [activeScenario, setActiveScenario] = useState<"minimum" | "expected" | "premium">(
    "expected"
  );
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<unknown>(null);

  useEffect(() => {
    fetchEstimate(params.id)
      .then((data) => setEstimate(data))
      .catch((err) => setError(err))
      .finally(() => setLoading(false));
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

  const scenario: ScenarioBreakdown = estimate.scenarios[activeScenario];
  const partial =
    estimate.is_partial === true ||
    estimate.missing_rates_count > 0 ||
    estimate.estimate_status?.toLowerCase() === "partial";

  return (
    <div className="py-8 text-slate-900">
      <div className="mx-auto max-w-6xl space-y-6 px-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <Button variant="outline" size="sm" asChild>
              <Link href={`/estimates/${estimate.id}`}>
                <ArrowLeft className="h-4 w-4" />
                Estimate Summary
              </Link>
            </Button>
            <div>
              <span className={`mb-1 inline-flex rounded-full border px-2.5 py-0.5 text-xs font-semibold uppercase ${partial ? "border-red-300 bg-red-50 text-red-800" : "border-emerald-200 bg-emerald-50 text-emerald-800"}`}>
                {partial ? "Partial estimate" : estimate.estimate_status || "Complete estimate"}
              </span>
              <h1 className="text-2xl font-semibold text-slate-950">
                Detailed Cost Breakdown
              </h1>
              <p className="text-sm text-slate-600">
                {estimate.region}
                {estimate.city ? ` (${estimate.city})` : ""} · {estimate.rate_type} ·{" "}
                {estimate.currency} · Confidence: {estimate.confidence_level.toUpperCase()} ·{" "}
                {estimate.data_coverage_pct}% coverage
              </p>
            </div>
          </div>
        </div>

        <div className="grid gap-3 sm:grid-cols-3">
            {(["minimum", "expected", "premium"] as const).map((scenarioName) => {
              const scenarioData = estimate.scenarios[scenarioName];
              const active = activeScenario === scenarioName;
              return (
                <button
                  key={scenarioName}
                  type="button"
                  aria-pressed={active}
                  onClick={() => setActiveScenario(scenarioName)}
                  className={`rounded-lg border bg-card p-4 text-left shadow-sm transition-colors ${active ? "border-primary ring-1 ring-primary" : "hover:bg-accent"}`}
                >
                  <span className="block text-xs font-semibold uppercase text-muted-foreground">{scenarioName}</span>
                  <span className="mt-1 block text-xl font-semibold tabular-nums">
                    <CurrencyValue amount={scenarioData.total_project_cost} currency={estimate.currency} />
                  </span>
                  <span className="mt-1 block text-xs text-muted-foreground tabular-nums">
                    {scenarioData.total_hours} hrs · {scenarioData.timeline_weeks} weeks
                  </span>
                </button>
              );
            })}
          </div>

          {(estimate.warnings.length > 0 || estimate.estimate_status) && (
            <div className="rounded-md border border-amber-300 bg-amber-50 p-4 text-sm text-amber-900">
              <div className="font-semibold">
                Estimate status: {estimate.estimate_status || (estimate.is_partial ? "partial" : "complete")}
              </div>
              {estimate.warnings.length > 0 && (
                <ul className="mt-2 list-disc space-y-1 pl-5 text-xs">
                  {estimate.warnings.map((warning, index) => <li key={index}>{warning}</li>)}
                </ul>
              )}
            </div>
          )}

          {estimate.component_sourcing && (
            <Card>
              <CardHeader>
                <CardTitle className="text-base">Component provenance</CardTitle>
                <CardDescription>Source status reported by the estimate engine.</CardDescription>
              </CardHeader>
              <CardContent className="flex flex-wrap gap-2">
                {Object.entries(estimate.component_sourcing).map(([component, source]) => (
                  <span key={component} className="rounded-full border border-border bg-muted px-3 py-1 text-xs">
                    <span className="font-medium">{component}:</span> {source}
                  </span>
                ))}
              </CardContent>
            </Card>
          )}

        {(estimate.uses_demo_rates ||
          Object.values(estimate.component_sourcing || {}).some((v) => v === "DEMO")) && (
          <div className="flex items-start gap-3 rounded-md border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-900">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
            <span>
              <strong>DEMO Rates Warning:</strong> One or more estimate components use placeholder
              DEMO rates/configs.
            </span>
          </div>
        )}

        {partial && (
          <div className="rounded-md border border-red-300 bg-red-50 px-4 py-3 text-xs text-red-900">
            <strong>PARTIAL ESTIMATE:</strong> {estimate.missing_rates_count} missing rate(s)
            {estimate.missing_roles?.length ? ` — ${estimate.missing_roles.join(", ")}` : ""} are marked{" "}
            <strong>Unavailable</strong> below and excluded from totals.
          </div>
        )}

        {(estimate.rate_type === "employee" || estimate.rate_type_notice) && (
          <div className="rounded-md border border-slate-300 bg-slate-100 px-4 py-2.5 text-xs text-slate-800">
            <strong>Rate Type Notice:</strong>{" "}
            {estimate.rate_type_notice ||
              "Employee cost (annual salary converted via documented benefits, overhead, and utilization) — agency billing rate nahi."}
          </div>
        )}

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <Layers className="h-4 w-4" />
              Role-Wise WBS Effort & Cost ({activeScenario.toUpperCase()})
            </CardTitle>
            <CardDescription>
              Total Hours: {scenario.total_hours} hrs · Timeline: {scenario.timeline_weeks} weeks
            </CardDescription>
          </CardHeader>
          <CardContent className="overflow-x-auto">
            <table className="w-full min-w-[1050px] text-left text-sm">
              <thead className="border-b border-slate-200 text-xs uppercase text-slate-500">
                <tr>
                  <th className="py-2 pr-3">Task</th>
                  <th className="py-2 pr-3">Role</th>
                  <th className="py-2 pr-3">Complexity</th>
                  <th className="py-2 pr-3 text-right">Hours</th>
                  <th className="py-2 pr-3 text-right">Risk hrs</th>
                  <th className="py-2 pr-3 text-right">Hourly Rate</th>
                  <th className="py-2 pr-3 text-right">Line Cost</th>
                  <th className="py-2 pr-3">Source</th>
                  <th className="py-2 pr-3">Infrastructure</th>
                  <th className="py-2 pr-3">Dependencies</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {scenario.wbs_tasks.length === 0 ? (
                  <tr>
                    <td colSpan={10} className="py-8 text-center text-sm text-muted-foreground">
                      No WBS task lines were returned for this scenario.
                    </td>
                  </tr>
                ) : scenario.wbs_tasks.map((line, i) => (
                  <tr key={`${line.title}-${i}`}>
                    <td className="py-2 pr-3 font-medium text-slate-900">{line.title}</td>
                    <td className="py-2 pr-3 text-slate-700">{line.role_name}</td>
                    <td className="py-2 pr-3 capitalize text-slate-600">{line.complexity}</td>
                    <td className="py-2 pr-3 text-right tabular-nums">{line.scenario_hours}</td>
                    <td className="py-2 pr-3 text-right tabular-nums">{line.risk_allowance_hours}</td>
                    <td className="py-2 pr-3 text-right">
                      {line.rate_missing || line.hourly_rate === null ? (
                        <span className="font-medium text-red-700">Unavailable</span>
                      ) : (
                        <CurrencyValue amount={Number(line.hourly_rate)} currency={estimate.currency} />
                      )}
                    </td>
                    <td className="py-2 pr-3 text-right font-medium">
                      {line.rate_missing || line.line_cost === null ? (
                        <span className="text-red-700">Unavailable</span>
                      ) : (
                        <CurrencyValue amount={Number(line.line_cost)} currency={estimate.currency} />
                      )}
                    </td>
                    <td className="py-2 pr-3 text-xs text-slate-500">
                      {line.rate_source} {line.is_demo ? "(DEMO)" : ""}
                    </td>
                    <td className="py-2 pr-3 text-xs text-slate-600">{line.infrastructure_requirement || "Not specified"}</td>
                    <td className="py-2 pr-3 text-xs text-slate-600">
                      {line.dependencies.length ? line.dependencies.join(", ") : "None"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Scenario assumptions</CardTitle>
            <CardDescription>
              Assumptions used for the selected {activeScenario} scenario.
            </CardDescription>
          </CardHeader>
          <CardContent>
            {scenario.assumptions.length === 0 ? (
              <p className="text-sm text-muted-foreground">No assumptions were returned for this scenario.</p>
            ) : (
              <ul className="list-disc space-y-2 pl-5 text-sm text-muted-foreground">
                {scenario.assumptions.map((assumption, index) => <li key={index}>{assumption}</li>)}
              </ul>
            )}
          </CardContent>
        </Card>

        <div className="grid gap-6 md:grid-cols-2">
          <Card>
            <CardHeader>
              <CardTitle className="text-base">One-Time Project Cost Components</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2 text-sm">
              {[
                ["Development Cost", scenario.development_cost],
                ["Infrastructure Setup", scenario.infrastructure_setup],
                ["Software Licenses", scenario.software_licenses],
                ["Third-Party Services", scenario.third_party_services],
                ["QA & Testing", scenario.qa_and_testing],
                ["Project Management", scenario.project_management],
                ["Deployment", scenario.deployment],
                ["Contingency", scenario.contingency],
                ["Applicable Taxes", scenario.applicable_taxes],
              ].map(([label, val]) => (
                <div key={String(label)} className="flex justify-between border-b border-slate-100 py-1.5">
                  <span className="text-slate-600">{label}</span>
                  <span className="font-medium text-slate-900"><CurrencyValue amount={Number(val)} currency={estimate.currency} /></span>
                </div>
              ))}
              <div className="flex justify-between pt-2 text-base font-semibold text-slate-950">
                <span>Total Project Cost</span>
                <span><CurrencyValue amount={Number(scenario.total_project_cost)} currency={estimate.currency} /></span>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-base">Recurring Operating & Config Multipliers</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2 text-sm">
              {[
                ["Monthly Cloud", scenario.monthly_cloud],
                ["Monthly APIs", scenario.monthly_apis],
                ["Monthly Subscriptions", scenario.monthly_subscriptions],
                ["Monthly Monitoring", scenario.monthly_monitoring],
                ["Monthly Support", scenario.monthly_support],
                ["Total Monthly Operating", scenario.recurring_monthly_cost],
                ["Annual Maintenance", scenario.annual_maintenance],
                ["Total Annual Cost (12m + Maint)", scenario.annual_cost],
              ].map(([label, val]) => (
                <div key={String(label)} className="flex justify-between border-b border-slate-100 py-1.5">
                  <span className="text-slate-600">{label}</span>
                  <span className="font-medium text-slate-900"><CurrencyValue amount={Number(val)} currency={estimate.currency} /></span>
                </div>
              ))}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
