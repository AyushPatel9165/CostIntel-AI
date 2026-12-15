"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowLeft, Calculator } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { createEstimate } from "@/lib/api";

const CATEGORIES = [
  "Custom Software Development",
  "Web Application Development",
  "SaaS Development",
  "AI/ML Development",
  "RAG Systems",
  "AI Agents",
  "Workflow Automation",
  "Data Warehousing",
  "Cloud Migration",
  "Cybersecurity",
];

const REGIONS = [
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

export default function NewProjectEstimatorPage() {
  const router = useRouter();
  const [projectName, setProjectName] = useState("");
  const [category, setCategory] = useState("AI/ML Development");
  const [businessObjective, setBusinessObjective] = useState("");
  const [modulesText, setModulesText] = useState("User Portal, Admin Console, RAG Pipeline");
  const [integrationsText, setIntegrationsText] = useState("PostgreSQL, SSO");
  const [complexityLevel, setComplexityLevel] = useState<"low" | "medium" | "high" | "enterprise">("medium");
  const [securityLevel, setSecurityLevel] = useState<"standard" | "enhanced" | "regulated">("standard");
  const [dataVolume, setDataVolume] = useState<"low" | "medium" | "high" | "enterprise">("medium");
  const [region, setRegion] = useState("India");
  const [city, setCity] = useState("Bengaluru");
  const [rateType, setRateType] = useState<
    "employee" | "freelancer" | "agency" | "consulting" | "enterprise"
  >("agency");
  const [currency, setCurrency] = useState("INR");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError(null);
    setLoading(true);

    const modules = modulesText
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);
    const integrations = integrationsText
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);

    try {
      const estimate = await createEstimate({
        project_name: projectName,
        category,
        business_objective: businessObjective || undefined,
        modules,
        integrations,
        complexity_level: complexityLevel,
        security_level: securityLevel,
        data_volume: dataVolume,
        region,
        city: region === "India" ? city : undefined,
        rate_type: rateType,
        currency,
      });
      router.push(`/estimates/${estimate.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to calculate estimate");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 py-8">
      <div className="mx-auto max-w-4xl px-6">
        <div className="mb-6 flex items-center justify-between">
          <Button variant="ghost" size="sm" asChild>
            <Link href="/dashboard">
              <ArrowLeft className="h-4 w-4" />
              Back to dashboard
            </Link>
          </Button>
          <div className="flex items-center gap-2 text-sm font-medium text-slate-700">
            <Calculator className="h-4 w-4" />
            Deterministic Cost Engine
          </div>
        </div>

        <Card>
          <CardHeader>
            <CardTitle>New Project Estimator</CardTitle>
            <CardDescription>
              Configure structured project parameters. Costs are computed deterministically from
              Work Breakdown Structure hours, regional DB rates, and documented configuration ratios.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit} className="space-y-6">
              {error && (
                <div className="rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">
                  {error}
                </div>
              )}

              <div className="grid gap-4 md:grid-cols-2">
                <div className="space-y-2">
                  <Label htmlFor="projectName">Project name</Label>
                  <Input
                    id="projectName"
                    required
                    value={projectName}
                    onChange={(e) => setProjectName(e.target.value)}
                    placeholder="Enterprise Support RAG Platform"
                  />
                </div>

                <div className="space-y-2">
                  <Label htmlFor="category">Industry / Service category</Label>
                  <select
                    id="category"
                    value={category}
                    onChange={(e) => setCategory(e.target.value)}
                    className="flex h-10 w-full rounded-md border border-input bg-card px-3 py-2 text-sm"
                  >
                    {CATEGORIES.map((c) => (
                      <option key={c} value={c}>
                        {c}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="space-y-2">
                <Label htmlFor="objective">Business objective</Label>
                <Input
                  id="objective"
                  value={businessObjective}
                  onChange={(e) => setBusinessObjective(e.target.value)}
                  placeholder="Automate L1 support ticket triage and knowledge retrieval"
                />
              </div>

              <div className="grid gap-4 md:grid-cols-2">
                <div className="space-y-2">
                  <Label htmlFor="modules">Modules (comma-separated)</Label>
                  <Input
                    id="modules"
                    value={modulesText}
                    onChange={(e) => setModulesText(e.target.value)}
                    placeholder="User Portal, Admin Console, RAG Pipeline"
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="integrations">External integrations (comma-separated)</Label>
                  <Input
                    id="integrations"
                    value={integrationsText}
                    onChange={(e) => setIntegrationsText(e.target.value)}
                    placeholder="CRM, Payment Gateway, Slack"
                  />
                </div>
              </div>

              <div className="grid gap-4 md:grid-cols-3">
                <div className="space-y-2">
                  <Label htmlFor="complexity">Complexity</Label>
                  <select
                    id="complexity"
                    value={complexityLevel}
                    onChange={(e) =>
                      setComplexityLevel(e.target.value as "low" | "medium" | "high" | "enterprise")
                    }
                    className="flex h-10 w-full rounded-md border border-input bg-card px-3 py-2 text-sm"
                  >
                    <option value="low">Low</option>
                    <option value="medium">Medium</option>
                    <option value="high">High</option>
                    <option value="enterprise">Enterprise</option>
                  </select>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="security">Security level</Label>
                  <select
                    id="security"
                    value={securityLevel}
                    onChange={(e) =>
                      setSecurityLevel(e.target.value as "standard" | "enhanced" | "regulated")
                    }
                    className="flex h-10 w-full rounded-md border border-input bg-card px-3 py-2 text-sm"
                  >
                    <option value="standard">Standard</option>
                    <option value="enhanced">Enhanced</option>
                    <option value="regulated">Regulated (SOC2/HIPAA)</option>
                  </select>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="dataVolume">Data volume</Label>
                  <select
                    id="dataVolume"
                    value={dataVolume}
                    onChange={(e) =>
                      setDataVolume(e.target.value as "low" | "medium" | "high" | "enterprise")
                    }
                    className="flex h-10 w-full rounded-md border border-input bg-card px-3 py-2 text-sm"
                  >
                    <option value="low">Low</option>
                    <option value="medium">Medium</option>
                    <option value="high">High</option>
                    <option value="enterprise">Enterprise</option>
                  </select>
                </div>
              </div>

              <div className="grid gap-4 md:grid-cols-4">
                <div className="space-y-2">
                  <Label htmlFor="region">Market region</Label>
                  <select
                    id="region"
                    value={region}
                    onChange={(e) => {
                      const next = e.target.value;
                      setRegion(next);
                      setCurrency(next === "India" ? "INR" : "USD");
                    }}
                    className="flex h-10 w-full rounded-md border border-input bg-card px-3 py-2 text-sm"
                  >
                    {REGIONS.map((r) => (
                      <option key={r} value={r}>
                        {r}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="city">City (India-first)</Label>
                  <select
                    id="city"
                    disabled={region !== "India"}
                    value={city}
                    onChange={(e) => setCity(e.target.value)}
                    className="flex h-10 w-full rounded-md border border-input bg-card px-3 py-2 text-sm disabled:opacity-50"
                  >
                    {INDIA_CITIES.map((c) => (
                      <option key={c} value={c}>
                        {c}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="rateType">Engagement model</Label>
                  <select
                    id="rateType"
                    value={rateType}
                    onChange={(e) =>
                      setRateType(
                        e.target.value as
                          | "employee"
                          | "freelancer"
                          | "agency"
                          | "consulting"
                          | "enterprise"
                      )
                    }
                    className="flex h-10 w-full rounded-md border border-input bg-card px-3 py-2 text-sm"
                  >
                    <option value="employee">In-house Employee</option>
                    <option value="freelancer">Freelancer</option>
                    <option value="agency">Software Agency</option>
                    <option value="consulting">Consulting Firm</option>
                    <option value="enterprise">Enterprise Vendor</option>
                  </select>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="currency">Currency</Label>
                  <select
                    id="currency"
                    value={currency}
                    onChange={(e) => setCurrency(e.target.value)}
                    className="flex h-10 w-full rounded-md border border-input bg-card px-3 py-2 text-sm"
                  >
                    <option value="INR">INR</option>
                    <option value="USD">USD</option>
                  </select>
                </div>
              </div>

              <div className="flex justify-end gap-3 pt-2">
                <Button type="button" variant="outline" asChild>
                  <Link href="/dashboard">Cancel</Link>
                </Button>
                <Button type="submit" disabled={loading}>
                  {loading ? "Calculating..." : "Calculate Deterministic Estimate"}
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
