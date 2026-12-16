"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { ArrowLeft, Calculator, Plus, Save, Trash2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { CardGridSkeleton, EmptyState, ErrorBanner, InlineAlert } from "@/components/ui/states";
import {
  ApiRequestError,
  analyzeProjectRequirements,
  createEstimate,
  fetchProject,
  fetchProjectRequirements,
  fetchProjectScope,
  generateOrSaveScope,
  updateProjectRequirements,
} from "@/lib/api";
import type { Project } from "@/types/auth";
import type { ProjectRequirement, ScopeTask } from "@/types/requirement";

const COMPLEXITIES = ["low", "medium", "high", "enterprise"] as const;
const RATE_TYPES = ["employee", "freelancer", "agency", "consulting", "enterprise"] as const;
const SECURITY_LEVELS = ["standard", "enhanced", "regulated"] as const;

function isNotFound(error: unknown) {
  return error instanceof ApiRequestError && error.status === 404 ||
    error instanceof Error &&
    (/request failed\s*\(404\)/i.test(error.message) ||
      /requirements not found/i.test(error.message));
}

function validateScope(tasks: ScopeTask[], modules: string[]) {
  if (modules.some((module) => !module.trim())) return "Module names cannot be blank.";
  if (new Set(modules.map((module) => module.trim().toLowerCase())).size !== modules.length) {
    return "Module names must be unique.";
  }
  for (const [index, task] of tasks.entries()) {
    if (task.title.trim().length < 2) return `Task ${index + 1} needs a title of at least 2 characters.`;
    if (task.role_code.trim().length < 2) return `Task ${index + 1} needs a role code of at least 2 characters.`;
    if (!COMPLEXITIES.includes(task.complexity as (typeof COMPLEXITIES)[number])) {
      return `Choose a valid complexity for task ${index + 1}.`;
    }
    const hours = Number(task.estimated_hours);
    const riskHours = Number(task.risk_allowance_hours);
    if (!Number.isFinite(hours) || hours <= 0) return `Task ${index + 1} estimated hours must be greater than zero.`;
    if (!Number.isFinite(riskHours) || riskHours < 0) return `Task ${index + 1} risk allowance must be zero or more.`;
  }
  return null;
}

function normalizeValue(value: string, values: readonly string[], fallback: string) {
  return values.includes(value) ? value : fallback;
}

export default function ProjectScopeBreakdownPage() {
  const { id: projectId } = useParams<{ id: string }>();
  const router = useRouter();
  const [project, setProject] = useState<Project | null>(null);
  const [req, setReq] = useState<ProjectRequirement | null>(null);
  const [description, setDescription] = useState("");
  const [modules, setModules] = useState<string[]>([]);
  const [tasks, setTasks] = useState<ScopeTask[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState<"scope" | "estimate" | "analyze" | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [validationError, setValidationError] = useState<string | null>(null);

  const loadScope = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const loadedProject = await fetchProject(projectId);
      setProject(loadedProject);
      setDescription(loadedProject.description || "");

      let requirement: ProjectRequirement | null = null;
      try {
        requirement = await fetchProjectRequirements(projectId);
      } catch (requestError) {
        if (!isNotFound(requestError)) throw requestError;
      }
      setReq(requirement);

      if (!requirement) {
        setModules([]);
        setTasks([]);
        return;
      }

      const loadedScope = await fetchProjectScope(projectId);
      if (loadedScope.tasks.length === 0 && loadedProject.status === "draft") {
        const generated = await generateOrSaveScope(projectId, {
          regenerate_from_requirements: true,
        });
        setTasks(generated.tasks);
        setModules(generated.modules.map((module) => module.name));
      } else {
        setTasks(loadedScope.tasks);
        setModules(
          loadedScope.modules.length > 0
            ? loadedScope.modules.map((module) => module.name)
            : requirement.modules
        );
      }
    } catch (loadError) {
      setError(loadError);
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  useEffect(() => {
    void loadScope();
  }, [loadScope]);

  const totals = useMemo(
    () =>
      tasks.reduce(
        (sum, task) => ({
          hours: sum.hours + (Number.isFinite(Number(task.estimated_hours)) ? Number(task.estimated_hours) : 0),
          risk: sum.risk + (Number.isFinite(Number(task.risk_allowance_hours)) ? Number(task.risk_allowance_hours) : 0),
        }),
        { hours: 0, risk: 0 }
      ),
    [tasks]
  );

  function updateTask(index: number, patch: Partial<ScopeTask>) {
    setTasks((current) => current.map((task, taskIndex) => (
      taskIndex === index ? { ...task, ...patch } : task
    )));
    setValidationError(null);
  }

  function validateBeforeSave() {
    const message = validateScope(tasks, modules);
    setValidationError(message);
    return message === null;
  }

  async function persistScope() {
    if (!req) throw new Error("Analyze project requirements before saving the scope.");
    const moduleNames = modules.map((module) => module.trim()).filter(Boolean);
    const updatedRequirement = await updateProjectRequirements(projectId, {
      modules: moduleNames,
    });
    setReq(updatedRequirement);
    const savedScope = await generateOrSaveScope(projectId, {
      regenerate_from_requirements: false,
      tasks: tasks.map((task) => ({
        ...task,
        title: task.title.trim(),
        role_code: task.role_code.trim(),
        estimated_hours: Number(task.estimated_hours),
        risk_allowance_hours: Number(task.risk_allowance_hours),
        infrastructure_requirement: task.infrastructure_requirement?.trim() || "Standard",
      })),
    });
    setTasks(savedScope.tasks);
    setModules(savedScope.modules.map((module) => module.name));
    return savedScope;
  }

  async function handleAnalyze() {
    if (description.trim().length < 10) {
      setValidationError("Add a project description of at least 10 characters before analyzing.");
      return;
    }
    setSaving("analyze");
    setError(null);
    setValidationError(null);
    try {
      const analyzed = await analyzeProjectRequirements(projectId, {
        description: description.trim(),
      });
      setReq(analyzed);
      const generated = await generateOrSaveScope(projectId, {
        regenerate_from_requirements: true,
      });
      setTasks(generated.tasks);
      setModules(generated.modules.map((module) => module.name));
      setProject((current) => current ? { ...current, status: "scoped" } : current);
    } catch (analysisError) {
      setError(analysisError);
    } finally {
      setSaving(null);
    }
  }

  async function handleSaveScope() {
    if (!validateBeforeSave()) return;
    setSaving("scope");
    setError(null);
    try {
      await persistScope();
      setProject((current) => current ? { ...current, status: "scoped" } : current);
    } catch (saveError) {
      setError(saveError);
    } finally {
      setSaving(null);
    }
  }

  async function handleGetEstimate() {
    if (!req || !validateBeforeSave()) return;
    setSaving("estimate");
    setError(null);
    try {
      const savedScope = await persistScope();
      const estimate = await createEstimate({
        project_id: projectId,
        category: req.category,
        business_objective: req.business_objective || undefined,
        modules: modules.map((module) => module.trim()).filter(Boolean),
        integrations: req.integrations,
        complexity_level: normalizeValue(req.complexity_level, COMPLEXITIES, "medium") as
          | "low"
          | "medium"
          | "high"
          | "enterprise",
        security_level: normalizeValue(req.security_level, SECURITY_LEVELS, "standard") as
          | "standard"
          | "enhanced"
          | "regulated",
        data_volume: normalizeValue(req.data_volume, COMPLEXITIES, "medium") as
          | "low"
          | "medium"
          | "high"
          | "enterprise",
        region: req.region,
        city: req.city || undefined,
        rate_type: normalizeValue(req.rate_type, RATE_TYPES, "agency") as
          | "employee"
          | "freelancer"
          | "agency"
          | "consulting"
          | "enterprise",
        currency: req.currency,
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
      router.push(`/estimates/${estimate.id}`);
    } catch (estimateError) {
      setError(estimateError);
    } finally {
      setSaving(null);
    }
  }

  if (loading) {
    return (
      <div className="mx-auto max-w-6xl space-y-6 px-6 py-8">
        <div className="h-8 w-64 animate-pulse rounded bg-muted" />
        <CardGridSkeleton cards={3} />
      </div>
    );
  }

  if (error && !project) {
    return (
      <div className="mx-auto max-w-3xl px-6 py-16">
        <ErrorBanner error={error} onRetry={() => void loadScope()} />
      </div>
    );
  }

  if (!project) return null;

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-6 py-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <Button variant="ghost" size="sm" asChild>
            <Link href={`/projects/${projectId}`}>
              <ArrowLeft className="h-4 w-4" />
              {project.name}
            </Link>
          </Button>
          <h1 className="mt-2 text-2xl font-semibold">Scope &amp; WBS</h1>
          <p className="text-sm text-muted-foreground">
            Edit modules and task inputs; estimates use only the saved, validated WBS.
          </p>
        </div>
        {req && (
          <div className="flex flex-wrap gap-2">
            <Button variant="outline" onClick={handleSaveScope} disabled={saving !== null}>
              <Save className="h-4 w-4" />
              {saving === "scope" ? "Saving..." : "Save Scope"}
            </Button>
            <Button onClick={handleGetEstimate} disabled={saving !== null || tasks.length === 0}>
              <Calculator className="h-4 w-4" />
              {saving === "estimate" ? "Generating..." : "Generate Estimate"}
            </Button>
          </div>
        )}
      </div>

      {error !== null && <ErrorBanner error={error} onRetry={() => void loadScope()} />}
      {validationError && (
        <InlineAlert title="Review scope fields">{validationError}</InlineAlert>
      )}

      {!req ? (
        <Card>
          <CardHeader>
            <CardTitle>Analyze this project to create its scope</CardTitle>
            <CardDescription>
              No saved requirements were found. Provide a description to generate an editable WBS for {project.name}.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <Label htmlFor="project-description">Project description</Label>
            <textarea
              id="project-description"
              rows={5}
              value={description}
              onChange={(event) => setDescription(event.target.value)}
              className="w-full rounded-md border border-input bg-card px-3 py-2 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
            />
            <Button onClick={handleAnalyze} disabled={saving !== null}>
              {saving === "analyze" ? "Analyzing..." : "Analyze and build scope"}
            </Button>
          </CardContent>
        </Card>
      ) : (
        <>
          <section className="grid gap-4 sm:grid-cols-3" aria-label="Scope totals">
            <Card><CardContent className="p-5"><p className="text-sm text-muted-foreground">Modules</p><p className="mt-1 text-2xl font-semibold tabular-nums">{modules.length}</p></CardContent></Card>
            <Card><CardContent className="p-5"><p className="text-sm text-muted-foreground">Estimated hours</p><p className="mt-1 text-2xl font-semibold tabular-nums">{totals.hours.toLocaleString()} hrs</p></CardContent></Card>
            <Card><CardContent className="p-5"><p className="text-sm text-muted-foreground">Risk allowance</p><p className="mt-1 text-2xl font-semibold tabular-nums">{totals.risk.toLocaleString()} hrs</p></CardContent></Card>
          </section>

          <Card>
            <CardHeader className="flex flex-row items-start justify-between gap-4">
              <div>
                <CardTitle>Project modules</CardTitle>
                <CardDescription>
                  Module changes are saved with the existing project requirements endpoint.
                </CardDescription>
              </div>
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => setModules((current) => [...current, ""])}
              >
                <Plus className="h-4 w-4" />Add module
              </Button>
            </CardHeader>
            <CardContent className="space-y-2">
              {modules.length === 0 ? (
                <EmptyState title="No modules" description="Add a module if this project scope should be organized into modules." className="min-h-36" />
              ) : modules.map((module, index) => (
                <div key={`${index}-${module}`} className="flex gap-2">
                  <Input
                    aria-label={`Module ${index + 1} name`}
                    value={module}
                    onChange={(event) => {
                      const next = [...modules];
                      next[index] = event.target.value;
                      setModules(next);
                      setValidationError(null);
                    }}
                    placeholder="Module name"
                  />
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    aria-label={`Remove module ${index + 1}`}
                    onClick={() => setModules(modules.filter((_, moduleIndex) => moduleIndex !== index))}
                  >
                    <Trash2 className="h-4 w-4" />
                  </Button>
                </div>
              ))}
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-start justify-between gap-4">
              <div>
                <CardTitle>WBS tasks ({tasks.length})</CardTitle>
                <CardDescription>
                  Hours, risk allowance, role, complexity, dependencies, and infrastructure are persisted per task.
                </CardDescription>
              </div>
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => setTasks((current) => [...current, {
                  title: "",
                  role_code: "fullstack_dev",
                  complexity: "medium",
                  estimated_hours: 32,
                  risk_allowance_hours: 4,
                  infrastructure_requirement: "Standard",
                  dependencies: [],
                }])}
              >
                <Plus className="h-4 w-4" />Add task
              </Button>
            </CardHeader>
            <CardContent className="space-y-4">
              {tasks.length === 0 ? (
                <EmptyState title="No WBS tasks" description="Add a task or regenerate the scope from project requirements." className="min-h-36" />
              ) : tasks.map((task, index) => (
                <div key={task.id || `task-${index}`} className="rounded-lg border border-border p-4">
                  <div className="mb-4 flex items-center justify-between">
                    <h3 className="text-sm font-semibold">Task {index + 1}</h3>
                    <Button
                      type="button"
                      variant="ghost"
                      size="sm"
                      aria-label={`Remove task ${index + 1}`}
                      onClick={() => setTasks(tasks.filter((_, taskIndex) => taskIndex !== index))}
                    >
                      <Trash2 className="h-4 w-4" />
                    </Button>
                  </div>
                  <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
                    <div className="space-y-1.5 md:col-span-2 xl:col-span-1">
                      <Label htmlFor={`task-title-${index}`}>Task title</Label>
                      <Input id={`task-title-${index}`} value={task.title} onChange={(event) => updateTask(index, { title: event.target.value })} />
                    </div>
                    <div className="space-y-1.5">
                      <Label htmlFor={`task-role-${index}`}>Role code</Label>
                      <Input id={`task-role-${index}`} value={task.role_code} onChange={(event) => updateTask(index, { role_code: event.target.value })} />
                    </div>
                    <div className="space-y-1.5">
                      <Label htmlFor={`task-complexity-${index}`}>Complexity</Label>
                      <select id={`task-complexity-${index}`} value={task.complexity} onChange={(event) => updateTask(index, { complexity: event.target.value })} className="h-10 w-full rounded-md border border-input bg-card px-3 text-sm">
                        {COMPLEXITIES.map((complexity) => <option key={complexity} value={complexity}>{complexity}</option>)}
                      </select>
                    </div>
                    <div className="space-y-1.5">
                      <Label htmlFor={`task-hours-${index}`}>Estimated hours</Label>
                      <Input id={`task-hours-${index}`} type="number" min="0.25" step="0.25" value={task.estimated_hours} onChange={(event) => updateTask(index, { estimated_hours: event.target.value })} />
                    </div>
                    <div className="space-y-1.5">
                      <Label htmlFor={`task-risk-${index}`}>Risk allowance hours</Label>
                      <Input id={`task-risk-${index}`} type="number" min="0" step="0.25" value={task.risk_allowance_hours} onChange={(event) => updateTask(index, { risk_allowance_hours: event.target.value })} />
                    </div>
                    <div className="space-y-1.5">
                      <Label htmlFor={`task-infrastructure-${index}`}>Infrastructure requirement</Label>
                      <Input id={`task-infrastructure-${index}`} value={task.infrastructure_requirement || ""} onChange={(event) => updateTask(index, { infrastructure_requirement: event.target.value })} />
                    </div>
                    <div className="space-y-1.5 md:col-span-2 xl:col-span-3">
                      <Label htmlFor={`task-dependencies-${index}`}>Dependencies (comma-separated task titles)</Label>
                      <Input
                        id={`task-dependencies-${index}`}
                        value={task.dependencies.join(", ")}
                        onChange={(event) => updateTask(index, {
                          dependencies: event.target.value.split(",").map((value) => value.trim()).filter(Boolean),
                        })}
                        placeholder="Requirements review, API contract"
                      />
                    </div>
                  </div>
                </div>
              ))}
            </CardContent>
          </Card>
        </>
      )}
    </div>
  );
}
