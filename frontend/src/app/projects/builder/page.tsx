"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowLeft, Calculator, HelpCircle, ShieldAlert, Sparkles } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  analyzeProjectRequirements,
  createEstimate,
  createProjectRecord,
  generateOrSaveScope,
  updateProjectRequirements,
} from "@/lib/api";
import type { ProjectRequirement } from "@/types/requirement";

export default function ConversationalProjectBuilderPage() {
  const router = useRouter();
  const [projectId, setProjectId] = useState<string | null>(null);
  const [projectName, setProjectName] = useState("");
  const [description, setDescription] = useState("");
  const [region, setRegion] = useState("India");
  const [city, setCity] = useState("Bengaluru");
  const [currency, setCurrency] = useState("INR");
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [req, setReq] = useState<ProjectRequirement | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleAnalyze(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      let pid = projectId;
      if (!pid) {
        const proj = await createProjectRecord({
          name: projectName,
          description,
          target_country: region,
          target_city: region === "India" ? city : undefined,
          currency,
        });
        pid = proj.id;
        setProjectId(pid);
      }
      const analyzed = await analyzeProjectRequirements(pid, {
        description,
        answers: Object.keys(answers).length > 0 ? answers : undefined,
      });
      setReq(analyzed);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Requirement analysis failed");
    } finally {
      setLoading(false);
    }
  }

  async function handleSaveAndViewScope() {
    if (!projectId || !req) return;
    setLoading(true);
    setError(null);
    try {
      await updateProjectRequirements(projectId, {
        category: req.category,
        business_objective: req.business_objective || undefined,
        modules: req.modules,
        integrations: req.integrations,
        security_level: req.security_level,
        complexity_level: req.complexity_level,
        data_volume: req.data_volume,
        deployment_type: req.deployment_type,
        availability_tier: req.availability_tier,
      });
      await generateOrSaveScope(projectId, { regenerate_from_requirements: true });
      router.push(`/projects/${projectId}/scope`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to generate scope");
    } finally {
      setLoading(false);
    }
  }

  async function handleGetEstimate() {
    if (!projectId || !req) return;
    setLoading(true);
    setError(null);
    try {
      const complexity = (
        ["low", "medium", "high", "enterprise"].includes(req.complexity_level)
          ? req.complexity_level
          : "medium"
      ) as "low" | "medium" | "high" | "enterprise";
      const security = (
        ["standard", "enhanced", "regulated"].includes(req.security_level)
          ? req.security_level
          : "standard"
      ) as "standard" | "enhanced" | "regulated";
      const volume = (
        ["low", "medium", "high", "enterprise"].includes(req.data_volume)
          ? req.data_volume
          : "medium"
      ) as "low" | "medium" | "high" | "enterprise";

      const est = await createEstimate({
        project_id: projectId,
        category: req.category,
        business_objective: req.business_objective || undefined,
        modules: req.modules,
        integrations: req.integrations,
        complexity_level: complexity,
        security_level: security,
        data_volume: volume,
        region,
        city: region === "India" ? city : undefined,
        rate_type: "agency",
        currency,
      });
      router.push(`/estimates/${est.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Estimate calculation failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 py-8">
      <div className="mx-auto max-w-5xl space-y-6 px-6">
        <div className="flex items-center justify-between">
          <Button variant="ghost" size="sm" asChild>
            <Link href="/dashboard">
              <ArrowLeft className="h-4 w-4" />
              Dashboard
            </Link>
          </Button>
          <div className="text-sm font-medium text-slate-700">Conversational Project Builder</div>
        </div>

        <div className="flex items-start gap-2.5 rounded-md border border-slate-200 bg-white px-4 py-3 text-xs text-slate-600">
          <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-slate-500" />
          <span>
            Privacy notice: If the free Gemini LLM tier is configured on the server, your project
            description is sent to Google Gemini solely to extract structured requirements (never
            costs). Avoid pasting confidential credentials or personal data.
          </span>
        </div>

        {error && (
          <div className="rounded-md border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
            {error}
          </div>
        )}

        <Card>
          <CardHeader>
            <CardTitle>Describe Your Project</CardTitle>
            <CardDescription>
              Explain what you want to build in plain language. The analyzer extracts structured
              requirements and asks follow-up questions for missing details—without inventing prices.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleAnalyze} className="space-y-4">
              <div className="grid gap-4 md:grid-cols-4">
                <div className="space-y-1.5 md:col-span-2">
                  <Label htmlFor="projectName">Project Name</Label>
                  <Input
                    id="projectName"
                    required
                    disabled={Boolean(projectId)}
                    value={projectName}
                    onChange={(e) => setProjectName(e.target.value)}
                    placeholder="Customer Support RAG & Workflow Platform"
                  />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="region">Target Market</Label>
                  <select
                    id="region"
                    value={region}
                    onChange={(e) => {
                      const val = e.target.value;
                      setRegion(val);
                      setCurrency(val === "India" ? "INR" : "USD");
                    }}
                    className="flex h-10 w-full rounded-md border border-input bg-card px-3 py-2 text-sm"
                  >
                    <option value="India">India</option>
                    <option value="United States">United States</option>
                  </select>
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="city">City</Label>
                  <Input
                    id="city"
                    disabled={region !== "India"}
                    value={city}
                    onChange={(e) => setCity(e.target.value)}
                  />
                </div>
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="description">Project Description</Label>
                <textarea
                  id="description"
                  required
                  rows={4}
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  placeholder="Example: We want an AI customer support automation portal with RAG search over our PDFs, admin dashboard, CRM integration, and role-based access control."
                  className="w-full rounded-md border border-input bg-card px-3 py-2 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                />
              </div>

              {req && req.follow_up_questions.length > 0 && (
                <div className="space-y-3 rounded-md border border-slate-200 bg-slate-50 p-4">
                  <div className="flex items-center gap-2 text-sm font-semibold text-slate-800">
                    <HelpCircle className="h-4 w-4 text-slate-600" />
                    Follow-up Questions (for unknown/missing fields)
                  </div>
                  {req.follow_up_questions.map((q, idx) => (
                    <div key={idx} className="space-y-1">
                      <Label className="text-xs text-slate-700">{q}</Label>
                      <Input
                        value={answers[q] || ""}
                        onChange={(e) => setAnswers({ ...answers, [q]: e.target.value })}
                        placeholder="Your answer..."
                      />
                    </div>
                  ))}
                </div>
              )}

              <Button type="submit" disabled={loading}>
                <Sparkles className="h-4 w-4" />
                {loading
                  ? "Analyzing..."
                  : req
                    ? "Re-Analyze with Answers"
                    : "Analyze Requirements"}
              </Button>
            </form>
          </CardContent>
        </Card>

        {req && (
          <Card>
            <CardHeader>
              <CardTitle>Structured Requirements (Editable)</CardTitle>
              <CardDescription>
                Extracted via <span className="font-mono">{req.analyzer_provider}</span>. Review or
                adjust fields before generating your deterministic WBS and cost estimate.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              {req.privacy_notice && (
                <p className="text-xs text-slate-500">{req.privacy_notice}</p>
              )}

              <div className="grid gap-4 md:grid-cols-2">
                <div className="space-y-1.5">
                  <Label>Category</Label>
                  <Input
                    value={req.category}
                    onChange={(e) => setReq({ ...req, category: e.target.value })}
                  />
                </div>
                <div className="space-y-1.5">
                  <Label>Complexity Level</Label>
                  <select
                    value={req.complexity_level}
                    onChange={(e) => setReq({ ...req, complexity_level: e.target.value })}
                    className="flex h-10 w-full rounded-md border border-input bg-card px-3 py-2 text-sm"
                  >
                    <option value="low">low</option>
                    <option value="medium">medium</option>
                    <option value="high">high</option>
                    <option value="enterprise">enterprise</option>
                    <option value="unknown">unknown</option>
                  </select>
                </div>
                <div className="space-y-1.5">
                  <Label>Modules (comma-separated)</Label>
                  <Input
                    value={req.modules.join(", ")}
                    onChange={(e) =>
                      setReq({
                        ...req,
                        modules: e.target.value
                          .split(",")
                          .map((s) => s.trim())
                          .filter(Boolean),
                      })
                    }
                  />
                </div>
                <div className="space-y-1.5">
                  <Label>Integrations (comma-separated)</Label>
                  <Input
                    value={req.integrations.join(", ")}
                    onChange={(e) =>
                      setReq({
                        ...req,
                        integrations: e.target.value
                          .split(",")
                          .map((s) => s.trim())
                          .filter(Boolean),
                      })
                    }
                  />
                </div>
                <div className="space-y-1.5">
                  <Label>Security Level</Label>
                  <select
                    value={req.security_level}
                    onChange={(e) => setReq({ ...req, security_level: e.target.value })}
                    className="flex h-10 w-full rounded-md border border-input bg-card px-3 py-2 text-sm"
                  >
                    <option value="standard">standard</option>
                    <option value="enhanced">enhanced</option>
                    <option value="regulated">regulated</option>
                    <option value="unknown">unknown</option>
                  </select>
                </div>
                <div className="space-y-1.5">
                  <Label>Data Volume</Label>
                  <select
                    value={req.data_volume}
                    onChange={(e) => setReq({ ...req, data_volume: e.target.value })}
                    className="flex h-10 w-full rounded-md border border-input bg-card px-3 py-2 text-sm"
                  >
                    <option value="low">low</option>
                    <option value="medium">medium</option>
                    <option value="high">high</option>
                    <option value="enterprise">enterprise</option>
                    <option value="unknown">unknown</option>
                  </select>
                </div>
              </div>

              <div className="flex flex-wrap justify-end gap-3 pt-2">
                <Button variant="outline" onClick={handleSaveAndViewScope} disabled={loading}>
                  Save & Edit Scope Breakdown
                </Button>
                <Button onClick={handleGetEstimate} disabled={loading}>
                  <Calculator className="h-4 w-4" />
                  Get Estimate
                </Button>
              </div>
            </CardContent>
          </Card>
        )}
      </div>
    </div>
  );
}
