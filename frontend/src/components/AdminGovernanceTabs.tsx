"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  Activity,
  BookOpen,
  Building2,
  Cpu,
  Database,
  RefreshCw,
  ShieldCheck,
  Users,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { EmptyState, ErrorBanner, TableSkeleton } from "@/components/ui/states";
import {
  fetchAdminOverview,
  fetchAuditLogs,
  fetchMe,
  fetchOrgUsers,
  updateOrgUserRole,
} from "@/lib/api";
import type { User } from "@/types/auth";
import type { AdminOverviewResponse, AuditLogItem } from "@/types/phase10";

const ROLES: User["role"][] = ["owner", "admin", "analyst", "member", "viewer"];

export function AdminGovernanceTabs() {
  const [activeTab, setActiveTab] = useState<"overview" | "users" | "audit">("overview");
  const [overview, setOverview] = useState<AdminOverviewResponse | null>(null);
  const [users, setUsers] = useState<User[]>([]);
  const [logs, setLogs] = useState<AuditLogItem[]>([]);
  const [currentRole, setCurrentRole] = useState<User["role"] | null>(null);
  const [roleUpdatingId, setRoleUpdatingId] = useState<string | null>(null);
  const [filteringLogs, setFilteringLogs] = useState(false);
  const [actionFilter, setActionFilter] = useState("");
  const [userFilter, setUserFilter] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  async function loadGovernance() {
    setLoading(true);
    setError(null);
    try {
      const [ov, usr, aud] = await Promise.all([
        fetchAdminOverview(),
        fetchOrgUsers(),
        fetchAuditLogs({ limit: 50 }),
      ]);
      const current = await fetchMe();
      setOverview(ov);
      setUsers(usr);
      setLogs(aud);
      setCurrentRole(current.user.role);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load admin governance data");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadGovernance();
  }, []);

  async function handleRoleChange(userId: string, role: User["role"]) {
    setError(null);
    setRoleUpdatingId(userId);
    try {
      const updated = await updateOrgUserRole(userId, role);
      setUsers((prev) => prev.map((u) => (u.id === userId ? updated : u)));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update role");
    } finally {
      setRoleUpdatingId(null);
    }
  }

  async function handleFilterLogs(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setFilteringLogs(true);
    try {
      const filtered = await fetchAuditLogs({
        action: actionFilter || undefined,
        user_id: userFilter || undefined,
        date_from: dateFrom || undefined,
        date_to: dateTo || undefined,
        limit: 100,
      });
      setLogs(filtered);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to filter audit logs");
    } finally {
      setFilteringLogs(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-2">
          <Button
            size="sm"
            variant={activeTab === "overview" ? "default" : "outline"}
            onClick={() => setActiveTab("overview")}
          >
            <Activity className="h-4 w-4" />
            Freshness & Verification
          </Button>
          <Button
            size="sm"
            variant={activeTab === "users" ? "default" : "outline"}
            onClick={() => setActiveTab("users")}
          >
            <Users className="h-4 w-4" />
            Users & Roles ({users.length})
          </Button>
          <Button
            size="sm"
            variant={activeTab === "audit" ? "default" : "outline"}
            onClick={() => setActiveTab("audit")}
          >
            <ShieldCheck className="h-4 w-4" />
            Audit Logs ({logs.length})
          </Button>
        </div>

        <div className="flex flex-wrap gap-2">
          <Button variant="outline" size="sm" asChild>
            <Link href="/admin/knowledge">
              <BookOpen className="h-3.5 w-3.5" />
              Knowledge Base
            </Link>
          </Button>
          <Button variant="outline" size="sm" asChild>
            <Link href="/companies">
              <Building2 className="h-3.5 w-3.5" />
              Companies
            </Link>
          </Button>
          <Button variant="outline" size="sm" asChild>
            <Link href="/data-sources">
              <Database className="h-3.5 w-3.5" />
              Data Sources
            </Link>
          </Button>
        </div>
      </div>

      {error && <ErrorBanner error={new Error(error)} />}

      {loading ? (
        <TableSkeleton rows={5} columns={4} />
      ) : (
        <>
          {activeTab === "overview" && overview && (
            <div className="space-y-6">
              <div className="grid gap-4 md:grid-cols-4">
                <Card>
                  <CardHeader className="pb-2">
                    <CardDescription>Org Users</CardDescription>
                    <CardTitle className="text-xl">{overview.counts.org_users}</CardTitle>
                  </CardHeader>
                </Card>
                <Card>
                  <CardHeader className="pb-2">
                    <CardDescription>Pricing Sources / Rates</CardDescription>
                    <CardTitle className="text-xl">
                      {overview.counts.pricing_sources} / {overview.counts.regional_rates}
                    </CardTitle>
                  </CardHeader>
                </Card>
                <Card>
                  <CardHeader className="pb-2">
                    <CardDescription>Companies / Knowledge Docs</CardDescription>
                    <CardTitle className="text-xl">
                      {overview.counts.companies} / {overview.counts.knowledge_documents}
                    </CardTitle>
                  </CardHeader>
                </Card>
                <Card>
                  <CardHeader className="pb-2">
                    <CardDescription>Datasets / Org Audit Logs</CardDescription>
                    <CardTitle className="text-xl">
                      {overview.counts.datasets} / {overview.counts.org_audit_logs}
                    </CardTitle>
                  </CardHeader>
                </Card>
              </div>

              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-base">
                    <Cpu className="h-4 w-4 text-slate-700" />
                    ML Models Status
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-2 text-sm text-slate-700">
                  <div>
                    <span className="mr-2 rounded bg-slate-200 px-2 py-0.5 text-xs font-semibold uppercase text-slate-800">
                      {overview.ml_models_status.status}
                    </span>
                    {overview.ml_models_status.message}
                  </div>
                  <div className="text-xs text-slate-600 tabular-nums">
                    Non-demo records:{" "}
                    <strong>{overview.ml_models_status.non_demo_records_count ?? 0}</strong> /{" "}
                    {overview.ml_models_status.target_records ?? 500} (insufficient data target 500)
                  </div>
                </CardContent>
              </Card>

              <div className="grid gap-6 lg:grid-cols-2">
                <Card>
                  <CardHeader>
                    <CardTitle className="text-base">Source Verification Summary</CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-3 text-sm">
                    {overview.source_verification_summary.length === 0 ? <EmptyState title="No verification records" description="No source verification summary was returned." className="min-h-32" /> : overview.source_verification_summary.map((bucket) => (
                      <div key={bucket.domain} className="rounded border border-slate-200 p-3">
                        <div className="font-medium capitalize text-slate-900">
                          {bucket.domain.replace("_", " ")}
                        </div>
                        <div className="mt-1 flex flex-wrap gap-2 text-xs text-slate-600">
                          {Object.keys(bucket.counts).length === 0 ? (
                            <span>No records</span>
                          ) : (
                            Object.entries(bucket.counts).map(([k, v]) => (
                              <span
                                key={k}
                                className="rounded bg-slate-100 px-2 py-0.5 font-medium"
                              >
                                {k}: {v}
                              </span>
                            ))
                          )}
                        </div>
                      </div>
                    ))}
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader>
                    <CardTitle className="text-base">Data Freshness Tracker</CardTitle>
                    <CardDescription>Age since collection / retrieval date</CardDescription>
                  </CardHeader>
                  <CardContent className="max-h-72 space-y-2 overflow-y-auto text-xs">
                    {overview.data_freshness.length === 0 ? (
                      <p className="text-slate-500">No dated sources recorded.</p>
                    ) : (
                      overview.data_freshness.map((item, idx) => (
                        <div
                          key={`${item.category}-${item.name}-${idx}`}
                          className="flex items-center justify-between rounded border border-slate-200 px-3 py-2"
                        >
                          <div>
                            <div className="font-medium text-slate-900">
                              {item.name}{" "}
                              {item.is_demo && (
                                <span className="ml-1 rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-semibold text-amber-800">
                                  DEMO
                                </span>
                              )}
                            </div>
                            <div className="text-slate-500">
                              {item.category} · {item.verification_status} · {item.last_updated}
                            </div>
                          </div>
                          <span
                            className={`rounded px-2 py-0.5 font-semibold uppercase ${
                              item.freshness_status === "fresh"
                                ? "bg-emerald-100 text-emerald-800"
                                : item.freshness_status === "aging"
                                  ? "bg-amber-100 text-amber-800"
                                  : "bg-red-100 text-red-800"
                            }`}
                          >
                            {item.age_days}d ({item.freshness_status})
                          </span>
                        </div>
                      ))
                    )}
                  </CardContent>
                </Card>
              </div>
            </div>
          )}

          {activeTab === "users" && (
            <Card>
              <CardHeader>
                <CardTitle className="text-base">Organization Users & Roles</CardTitle>
                <CardDescription>
                  Scoped strictly to your organization. Admins and Owners can adjust member roles.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-2">
                {users.length === 0 ? <EmptyState title="No organization users" description="No user records were returned for this organization." className="min-h-36" /> : users.map((u) => (
                  <div
                    key={u.id}
                    className="flex flex-wrap items-center justify-between gap-3 rounded border border-slate-200 p-3 text-sm"
                  >
                    <div>
                      <div className="font-medium text-slate-900">{u.full_name}</div>
                      <div className="text-xs text-slate-500">
                        {u.email} · ID: <span className="font-mono">{u.id}</span>
                      </div>
                    </div>
                    <select
                      value={u.role}
                      disabled={roleUpdatingId !== null}
                      onChange={(e) => handleRoleChange(u.id, e.target.value as User["role"])}
                      className="h-8 rounded border border-slate-300 bg-white px-2 text-xs font-medium uppercase"
                    >
                      {ROLES.filter((role) => role !== "owner" || currentRole === "owner").map((r) => (
                        <option key={r} value={r}>
                          {r}
                        </option>
                      ))}
                    </select>
                    {roleUpdatingId === u.id && <span className="text-xs text-muted-foreground">Saving role...</span>}
                  </div>
                ))}
              </CardContent>
            </Card>
          )}

          {activeTab === "audit" && (
            <Card>
              <CardHeader>
                <CardTitle className="text-base">Organization Audit Log Viewer</CardTitle>
                <CardDescription>Filter by action, user ID, or date range.</CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <form onSubmit={handleFilterLogs} className="grid gap-3 md:grid-cols-5">
                  <div>
                    <Label className="text-xs">Action</Label>
                    <Input
                      value={actionFilter}
                      onChange={(e) => setActionFilter(e.target.value)}
                      placeholder="e.g. report.download"
                    />
                  </div>
                  <div>
                    <Label className="text-xs">User</Label>
                    <select
                      value={userFilter}
                      onChange={(e) => setUserFilter(e.target.value)}
                      className="h-9 w-full rounded-md border border-slate-300 bg-white px-2 text-xs"
                    >
                      <option value="">All Users</option>
                      {users.map((u) => (
                        <option key={u.id} value={u.id}>
                          {u.email}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <Label className="text-xs">From Date</Label>
                    <Input
                      type="date"
                      value={dateFrom}
                      onChange={(e) => setDateFrom(e.target.value)}
                    />
                  </div>
                  <div>
                    <Label className="text-xs">To Date</Label>
                    <Input
                      type="date"
                      value={dateTo}
                      onChange={(e) => setDateTo(e.target.value)}
                    />
                  </div>
                  <div className="flex items-end">
                    <Button type="submit" size="sm" className="w-full" disabled={filteringLogs}>
                      <RefreshCw className={`h-3.5 w-3.5 ${filteringLogs ? "animate-spin" : ""}`} />
                      {filteringLogs ? "Filtering..." : "Filter Logs"}
                    </Button>
                  </div>
                </form>

                <div className="max-h-96 space-y-2 overflow-y-auto text-xs">
                  {logs.length === 0 ? <EmptyState title="No audit events found" description="There are no events matching this filter." className="min-h-32" /> : logs.map((l) => (
                    <div
                      key={l.id}
                      className="flex flex-wrap items-center justify-between gap-2 rounded border border-slate-200 px-3 py-2"
                    >
                      <div>
                        <span className="font-mono font-semibold text-slate-900">{l.action}</span>
                        <span className="ml-2 text-slate-500">
                          {l.resource_type}
                          {l.resource_id ? ` (${l.resource_id.slice(0, 8)}...)` : ""}
                        </span>
                      </div>
                      <span className="text-slate-500">
                        {new Date(l.created_at).toLocaleString()}
                      </span>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          )}
        </>
      )}
    </div>
  );
}
