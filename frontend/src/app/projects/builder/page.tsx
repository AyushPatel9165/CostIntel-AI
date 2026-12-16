"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowLeft, Calculator, HelpCircle, Plus, ShieldAlert, Sparkles, Trash2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { ErrorBanner, InlineAlert } from "@/components/ui/states";
import {
  analyzeProjectRequirements,
  createEstimate,
  createProjectRecord,
  generateOrSaveScope,
  updateProjectRequirements,
} from "@/lib/api";
import type { ProjectRequirement, ScopeTask } from "@/types/requirement";

const TASK_COMPLEXITIES = ["low", "medium", "high", "enterprise"] as const;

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
  const [scopeTasks, setScopeTasks] = useState<ScopeTask[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const [validationError, setValidationError] = useState<string | null>(null);

  async function handleAnalyze(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if ((!projectId && !projectName.trim()) || description.trim().length < 10) {
      setValidationError("Enter a project name and a description of at least 10 characters.");
      return;
    }
    setError(null);
    setValidationError(null);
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
        description: description.trim(),
        answers: Object.keys(answers).length > 0 ? answers : undefined,
      });
      setReq(analyzed);
      if (scopeTasks.length === 0) {
        const scope = await generateOrSaveScope(pid, { regenerate_from_requirements: true });
        setScopeTasks(scope.tasks);
      }
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  }

  async function saveRequirementChanges() {
    if (!projectId || !req) throw new Error("Analyze the project before saving requirements.");
    return updateProjectRequirements(projectId, {
      category: req.category,
      business_objective: req.business_objective || undefined,
      modules: req.modules.map((module) => module.trim()),
      integrations: req.integrations,
      complexity_level: req.complexity_level,
      security_level: req.security_level,
      data_volume: req.data_volume,
      deployment_type: req.deployment_type,
      availability_tier: req.availability_tier,
      region,
      city: region === "India" ? city : null,
      currency,
    });
  }

  function validateModules() {
    if (!req) return false;
    if (req.modules.some((module) => !module.trim())) {
      setValidationError("Module names cannot be blank.");
      return false;
    }
    const normalized = req.modules.map((module) => module.trim().toLowerCase());
    if (new Set(normalized).size !== normalized.length) {
      setValidationError("Module names must be unique.");
      return false;
    }
    setValidationError(null);
    return true;
  }

  function validateScopeTasks() {
    const invalidIndex = scopeTasks.findIndex((task) => {
      const hours = Number(task.estimated_hours);
      const riskHours = Number(task.risk_allowance_hours);
      return (
        task.title.trim().length < 2 ||
        task.role_code.trim().length < 2 ||
        !TASK_COMPLEXITIES.includes(task.complexity as (typeof TASK_COMPLEXITIES)[number]) ||
        !Number.isFinite(hours) ||
        hours <= 0 ||
        !Number.isFinite(riskHours) ||
        riskHours < 0
      );
    });
    if (invalidIndex !== -1) {
      setValidationError(
        `Complete task ${invalidIndex + 1}: enter a title, role, valid complexity, positive estimated hours, and non-negative risk hours.`,
      );
      return false;
    }
    setValidationError(null);
    return true;
  }

  function getScopeTotals() {
    return scopeTasks.reduce(
      (totals, task) => ({
        hours: totals.hours + (Number(task.estimated_hours) || 0),
        riskHours: totals.riskHours + (Number(task.risk_allowance_hours) || 0),
      }),
      { hours: 0, riskHours: 0 },
    );
  }

  function addScopeTask() {
    setScopeTasks((tasks) => [
      ...tasks,
      {
        title: "",
        role_code: "Software Engineer",
        complexity: "medium",
        estimated_hours: 8,
        risk_allowance_hours: 0,
        infrastructure_requirement: "Standard",
        dependencies: [],
      },
    ]);
  }

  function updateScopeTask(index: number, patch: Partial<ScopeTask>) {
    setScopeTasks((tasks) =>
      tasks.map((task, taskIndex) => (taskIndex === index ? { ...task, ...patch } : task)),
    );
    setValidationError(null);
  }

  async function saveScope() {
    if (!projectId) throw new Error("Create the project before saving its scope.");
    if (scopeTasks.length > 0 && !validateScopeTasks()) {
      throw new Error("Review the WBS tasks before continuing.");
    }
    return generateOrSaveScope(
      projectId,
      scopeTasks.length > 0
        ? {
            regenerate_from_requirements: false,
            tasks: scopeTasks.map((task) => ({
              ...task,
              title: task.title.trim(),
              role_code: task.role_code.trim(),
              estimated_hours: Number(task.estimated_hours),
              risk_allowance_hours: Number(task.risk_allowance_hours),
              infrastructure_requirement: task.infrastructure_requirement?.trim() || "Standard",
              dependencies: task.dependencies.map((dependency) => dependency.trim()).filter(Boolean),
            })),
          }
        : { regenerate_from_requirements: true },
    );
  }

  async function handleSaveAndViewScope() {
    if (!projectId || !req) return;
    if (!validateModules()) return;
    if (scopeTasks.length > 0 && !validateScopeTasks()) return;
    setLoading(true);
    setError(null);
    setValidationError(null);
    try {
      const savedRequirements = await saveRequirementChanges();
      setReq(savedRequirements);
      await saveScope();
      router.push(`/projects/${projectId}/scope`);
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  }

  async function handleGetEstimate() {
    if (!projectId || !req) return;
    if (!validateModules()) return;
    if (scopeTasks.length > 0 && !validateScopeTasks()) return;
    setLoading(true);
    setError(null);
    setValidationError(null);
    try {
      const savedRequirements = await saveRequirementChanges();
      setReq(savedRequirements);
      const savedScope = await saveScope();
      const complexity = (
        ["low", "medium", "high", "enterprise"].includes(savedRequirements.complexity_level)
          ? savedRequirements.complexity_level
          : "medium"
      ) as "low" | "medium" | "high" | "enterprise";
      const security = (
        ["standard", "enhanced", "regulated"].includes(savedRequirements.security_level)
          ? savedRequirements.security_level
          : "standard"
      ) as "standard" | "enhanced" | "regulated";
      const volume = (
        ["low", "medium", "high", "enterprise"].includes(savedRequirements.data_volume)
          ? savedRequirements.data_volume
          : "medium"
      ) as "low" | "medium" | "high" | "enterprise";

      const est = await createEstimate({
        project_id: projectId,
        category: savedRequirements.category,
        business_objective: savedRequirements.business_objective || undefined,
        modules: savedRequirements.modules,
        integrations: savedRequirements.integrations,
        complexity_level: complexity,
        security_level: security,
        data_volume: volume,
        region,
        city: region === "India" ? city : undefined,
        rate_type: "agency",
        currency,
        explicit_tasks: savedScope.tasks.map((task) => ({
          title: task.title,
          role_code: task.role_code,
          complexity: task.complexity,
          estimated_hours: task.estimated_hours,
          risk_allowance_hours: task.risk_allowance_hours,
          infrastructure_requirement: task.infrastructure_requirement || "Standard",
          dependencies: task.dependencies,
        })),
      });
      router.push(`/estimates/${est.id}`);
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="py-8">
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

        {error !== null && <ErrorBanner error={error} />}
        {validationError && <InlineAlert title="Review project details">{validationError}</InlineAlert>}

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

              <div className="space-y-3 rounded-md border border-border p-4">
                <div className="flex items-center justify-between gap-3">
                  <div>
                    <Label>Project modules</Label>
                    <p className="mt-1 text-xs text-muted-foreground">
                      Add or remove modules before generating the WBS.
                    </p>
                  </div>
                  <Button
                    type="button"
                    size="sm"
                    variant="outline"
                    onClick={() => setReq({ ...req, modules: [...req.modules, ""] })}
                  >
                    <Plus className="h-4 w-4" />Add module
                  </Button>
                </div>
                {req.modules.length === 0 ? (
                  <p className="text-sm text-muted-foreground">No modules added.</p>
                ) : req.modules.map((module, index) => (
                  <div key={`${index}-${module}`} className="flex gap-2">
                    <Input
                      aria-label={`Module ${index + 1} name`}
                      value={module}
                      onChange={(event) => {
                        const next = [...req.modules];
                        next[index] = event.target.value;
                        setReq({ ...req, modules: next });
                        setValidationError(null);
                      }}
                      placeholder="Module name"
                    />
                    <Button
                      type="button"
                      variant="ghost"
                      size="sm"
                      aria-label={`Remove module ${index + 1}`}
                      onClick={() => setReq({
                        ...req,
                        modules: req.modules.filter((_, moduleIndex) => moduleIndex !== index),
                      })}
                    >
                      <Trash2 className="h-4 w-4" />
                    </Button>
                  </div>
                ))}
              </div>

              <div className="space-y-4 rounded-md border border-border p-4">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <Label>Work breakdown structure</Label>
                    <p className="mt-1 text-xs text-muted-foreground">
                      Review generated tasks or add your own before saving the scope or estimating.
                    </p>
                  </div>
                  <Button type="button" size="sm" variant="outline" onClick={addScopeTask} disabled={loading}>
                    <Plus className="h-4 w-4" />Add task
                  </Button>
                </div>

                <div className="grid gap-3 rounded-md bg-muted/40 p-3 text-sm sm:grid-cols-3">
                  <p><span className="text-muted-foreground">Tasks:</span> {scopeTasks.length}</p>
                  <p><span className="text-muted-foreground">Estimated hours:</span> {getScopeTotals().hours.toLocaleString()}</p>
                  <p><span className="text-muted-foreground">Risk allowance:</span> {getScopeTotals().riskHours.toLocaleString()} hours</p>
                </div>

                {scopeTasks.length === 0 ? (
                  <p className="text-sm text-muted-foreground">
                    No tasks yet. Add a task to build the WBS manually.
                  </p>
                ) : (
                  <div className="space-y-4">
                    {scopeTasks.map((task, index) => (
                      <section key={task.id || `task-${index}`} className="space-y-3 rounded-md border border-border p-3">
                        <div className="flex items-center justify-between gap-2">
                          <h3 className="text-sm font-medium">Task {index + 1}</h3>
                          <Button
                            type="button"
                            size="sm"
                            variant="ghost"
                            aria-label={`Remove task ${index + 1}`}
                            disabled={loading}
                            onClick={() => setScopeTasks((tasks) => tasks.filter((_, taskIndex) => taskIndex !== index))}
                          >
                            <Trash2 className="h-4 w-4" />
                          </Button>
                        </div>
                        <div className="grid gap-3 md:grid-cols-2">
                          <div className="space-y-1.5">
                            <Label htmlFor={`builder-task-title-${index}`}>Task title</Label>
                            <Input
                              id={`builder-task-title-${index}`}
                              value={task.title}
                              disabled={loading}
                              onChange={(event) => updateScopeTask(index, { title: event.target.value })}
                            />
                          </div>
                          <div className="space-y-1.5">
                            <Label htmlFor={`builder-task-role-${index}`}>Role code</Label>
                            <Input
                              id={`builder-task-role-${index}`}
                              value={task.role_code}
                              disabled={loading}
                              onChange={(event) => updateScopeTask(index, { role_code: event.target.value })}
                            />
                          </div>
                          <div className="space-y-1.5">
                            <Label htmlFor={`builder-task-complexity-${index}`}>Complexity</Label>
                            <select
                              id={`builder-task-complexity-${index}`}
                              value={task.complexity}
                              disabled={loading}
                              onChange={(event) => updateScopeTask(index, { complexity: event.target.value })}
                              className="flex h-10 w-full rounded-md border border-input bg-card px-3 py-2 text-sm"
                            >
                              {TASK_COMPLEXITIES.map((complexity) => (
                                <option key={complexity} value={complexity}>{complexity}</option>
                              ))}
                            </select>
                          </div>
                          <div className="grid grid-cols-2 gap-3">
                            <div className="space-y-1.5">
                              <Label htmlFor={`builder-task-hours-${index}`}>Estimated hours</Label>
                              <Input
                                id={`builder-task-hours-${index}`}
                                type="number"
                                min="0.01"
                                step="0.5"
                                value={task.estimated_hours}
                                disabled={loading}
                                onChange={(event) => updateScopeTask(index, { estimated_hours: event.target.value })}
                              />
                            </div>
                            <div className="space-y-1.5">
                              <Label htmlFor={`builder-task-risk-${index}`}>Risk hours</Label>
                              <Input
                                id={`builder-task-risk-${index}`}
                                type="number"
                                min="0"
                                step="0.5"
                                value={task.risk_allowance_hours}
                                disabled={loading}
                                onChange={(event) => updateScopeTask(index, { risk_allowance_hours: event.target.value })}
                              />
                            </div>
                          </div>
                          <div className="space-y-1.5">
                            <Label htmlFor={`builder-task-infrastructure-${index}`}>Infrastructure requirement</Label>
                            <Input
                              id={`builder-task-infrastructure-${index}`}
                              value={task.infrastructure_requirement || ""}
                              disabled={loading}
                              onChange={(event) =>
                                updateScopeTask(index, { infrastructure_requirement: event.target.value })
                              }
                            />
                          </div>
                          <div className="space-y-1.5">
                            <Label htmlFor={`builder-task-dependencies-${index}`}>Dependencies (comma-separated)</Label>
                            <Input
                              id={`builder-task-dependencies-${index}`}
                              value={task.dependencies.join(", ")}
                              disabled={loading}
                              onChange={(event) =>
                                updateScopeTask(index, {
                                  dependencies: event.target.value.split(",").map((value) => value.trim()),
                                })
                              }
                            />
                          </div>
                        </div>
                      </section>
                    ))}
                  </div>
                )}
              </div>

              <div className="flex flex-wrap justify-end gap-3 pt-2">
                <Button type="button" variant="outline" onClick={handleSaveAndViewScope} disabled={loading}>
                  Save & Edit Scope Breakdown
                </Button>
                <Button type="button" onClick={handleGetEstimate} disabled={loading}>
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
