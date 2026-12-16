"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { AlertTriangle, ArrowLeft, Layers } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { fetchEstimate } from "@/lib/api";
import type { CostEstimate, ScenarioBreakdown } from "@/types/estimate";

function formatCurrency(amount: number, currency: string): string {
  return new Intl.NumberFormat(currency === "INR" ? "en-IN" : "en-US", {
    style: "currency",
    currency,
    maximumFractionDigits: 2,
  }).format(amount);
}

export default function DetailedCostBreakdownPage() {
  const params = useParams<{ id: string }>();
  const [estimate, setEstimate] = useState<CostEstimate | null>(null);
  const [activeScenario, setActiveScenario] = useState<"minimum" | "expected" | "premium">(
    "expected"
  );
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchEstimate(params.id)
      .then((data) => setEstimate(data))
      .catch((err) =>
        setError(err instanceof Error ? err.message : "Failed to load cost breakdown")
      )
      .finally(() => setLoading(false));
  }, [params.id]);

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50 text-sm text-slate-600">
        Loading detailed cost breakdown...
      </div>
    );
  }

  if (error || !estimate) {
    return (
      <div className="mx-auto max-w-4xl p-8">
        <div className="rounded-md border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          {error || "Estimate not found"}
        </div>
      </div>
    );
  }

  const scenario: ScenarioBreakdown = estimate.scenarios[activeScenario];

  return (
    <div className="min-h-screen bg-slate-50 py-8 text-slate-900">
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
              <h1 className="text-2xl font-semibold text-slate-950">
                Detailed Cost Breakdown
              </h1>
              <p className="text-sm text-slate-600">
                {estimate.region}
                {estimate.city ? ` (${estimate.city})` : ""} · {estimate.rate_type} ·{" "}
                {estimate.currency} · Confidence: {estimate.confidence_level.toUpperCase()}
              </p>
            </div>
          </div>

          <div className="flex gap-2">
            {(["minimum", "expected", "premium"] as const).map((key) => (
              <Button
                key={key}
                size="sm"
                variant={activeScenario === key ? "default" : "outline"}
                onClick={() => setActiveScenario(key)}
              >
                {key.charAt(0).toUpperCase() + key.slice(1)}
              </Button>
            ))}
          </div>
        </div>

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

        {(estimate.is_partial || estimate.missing_rates_count > 0) && (
          <div className="rounded-md border border-red-300 bg-red-50 px-4 py-3 text-xs text-red-900">
            <strong>PARTIAL ESTIMATE:</strong> Missing roles (
            {estimate.missing_roles?.join(", ") || estimate.missing_rates_count}) are marked{" "}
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
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 text-xs uppercase text-slate-500">
                <tr>
                  <th className="py-2 pr-3">Task</th>
                  <th className="py-2 pr-3">Role</th>
                  <th className="py-2 pr-3">Complexity</th>
                  <th className="py-2 pr-3">Hours</th>
                  <th className="py-2 pr-3">Hourly Rate</th>
                  <th className="py-2 pr-3">Line Cost</th>
                  <th className="py-2 pr-3">Source</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {scenario.wbs_tasks.map((line, i) => (
                  <tr key={`${line.title}-${i}`}>
                    <td className="py-2 pr-3 font-medium text-slate-900">{line.title}</td>
                    <td className="py-2 pr-3 text-slate-700">{line.role_name}</td>
                    <td className="py-2 pr-3 capitalize text-slate-600">{line.complexity}</td>
                    <td className="py-2 pr-3">{line.scenario_hours}</td>
                    <td className="py-2 pr-3">
                      {line.rate_missing || line.hourly_rate === null ? (
                        <span className="font-medium text-red-700">Unavailable</span>
                      ) : (
                        formatCurrency(Number(line.hourly_rate), estimate.currency)
                      )}
                    </td>
                    <td className="py-2 pr-3 font-medium">
                      {line.rate_missing || line.line_cost === null ? (
                        <span className="text-red-700">Unavailable</span>
                      ) : (
                        formatCurrency(Number(line.line_cost), estimate.currency)
                      )}
                    </td>
                    <td className="py-2 pr-3 text-xs text-slate-500">
                      {line.rate_source} {line.is_demo ? "(DEMO)" : ""}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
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
                  <span className="font-medium text-slate-900">
                    {formatCurrency(Number(val), estimate.currency)}
                  </span>
                </div>
              ))}
              <div className="flex justify-between pt-2 text-base font-semibold text-slate-950">
                <span>Total Project Cost</span>
                <span>{formatCurrency(Number(scenario.total_project_cost), estimate.currency)}</span>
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
                  <span className="font-medium text-slate-900">
                    {formatCurrency(Number(val), estimate.currency)}
                  </span>
                </div>
              ))}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
