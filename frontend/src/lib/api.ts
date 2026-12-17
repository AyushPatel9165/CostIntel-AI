import type { AuthResponse, Organization, Project, User } from "@/types/auth";
import type { CostEstimate, EstimateCreatePayload } from "@/types/estimate";
import type {
  DatasetInventoryRecord,
  ExchangeRateRecord,
  ImportBatchRecord,
  PricingSource,
  RegionalRateRecord,
  RoleOption,
} from "@/types/pricing";
import type { ProjectRequirement, ScopeBreakdown, ScopeTask } from "@/types/requirement";
import type { CompanyDetail, CompanyListResponse } from "@/types/company";
import type { QuotationRecord, RiskFinding } from "@/types/quotation";
import type { ChatMessageItem, ConversationDetail, ConversationItem } from "@/types/chat";
import type {
  KnowledgeDocumentItem,
  KnowledgeSearchResult,
  SimilarProjectItem,
} from "@/types/knowledge";
import type {
  AdminOverviewResponse,
  AuditLogItem,
  DashboardSummary,
  ProjectReportItem,
} from "@/types/phase10";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const CSRF_COOKIE_NAME = "costintel_csrf_token";
const UNSAFE_METHODS = new Set(["POST", "PUT", "PATCH", "DELETE"]);

let inMemoryCsrfToken: string | null = null;

export class ApiRequestError extends Error {
  constructor(
    message: string,
    public readonly status: number
  ) {
    super(message);
    this.name = "ApiRequestError";
  }
}

function readCsrfCookie(): string | null {
  if (typeof document === "undefined") return null;
  const match = document.cookie
    .split("; ")
    .find((row) => row.startsWith(`${CSRF_COOKIE_NAME}=`));
  return match ? decodeURIComponent(match.split("=").slice(1).join("=")) : null;
}

export function getCsrfToken(): string | null {
  return inMemoryCsrfToken || readCsrfCookie();
}

export function setCsrfToken(token: string | null): void {
  inMemoryCsrfToken = token;
}

export async function apiFetch(path: string, options: RequestInit = {}): Promise<Response> {
  const method = (options.method || "GET").toUpperCase();
  const headers = new Headers(options.headers || {});
  if (UNSAFE_METHODS.has(method)) {
    const csrf = getCsrfToken();
    if (csrf && !headers.has("X-CSRF-Token")) {
      headers.set("X-CSRF-Token", csrf);
    }
  }
  return fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
    credentials: "include",
  });
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers || {});
  if (!headers.has("Content-Type") && !(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }

  const res = await apiFetch(path, {
    ...options,
    headers,
  });

  if (!res.ok) {
    if (
      res.status === 401 &&
      typeof window !== "undefined" &&
      !window.location.pathname.startsWith("/login") &&
      !window.location.pathname.startsWith("/register")
    ) {
      inMemoryCsrfToken = null;
      window.location.replace("/login");
    }
    let message = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      if (data?.detail) {
        message = typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail);
      }
    } catch {
      // ignore non-JSON error body
    }
    throw new ApiRequestError(message, res.status);
  }

  return res.json() as Promise<T>;
}

export async function loginUser(email: string, password: string): Promise<AuthResponse> {
  const res = await request<AuthResponse>("/api/v1/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
  if (res.csrf_token) setCsrfToken(res.csrf_token);
  return res;
}

export async function registerUser(payload: {
  email: string;
  password: string;
  full_name: string;
  organization_name: string;
  country: string;
  city?: string;
}): Promise<AuthResponse> {
  const res = await request<AuthResponse>("/api/v1/auth/register", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  if (res.csrf_token) setCsrfToken(res.csrf_token);
  return res;
}

export async function logoutUser(): Promise<void> {
  try {
    await request<{ status: string }>("/api/v1/auth/logout", { method: "POST" });
  } finally {
    setCsrfToken(null);
  }
}

export async function fetchMe(): Promise<{
  user: User;
  organization: Organization;
  csrf_token?: string;
}> {
  const res = await request<{
    user: User;
    organization: Organization;
    csrf_token?: string;
  }>("/api/v1/auth/me");
  if (res.csrf_token) setCsrfToken(res.csrf_token);
  return res;
}

export async function fetchProjects(): Promise<Project[]> {
  return request<Project[]>("/api/v1/projects");
}

export async function createEstimate(payload: EstimateCreatePayload): Promise<CostEstimate> {
  return request<CostEstimate>("/api/v1/estimates", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function fetchEstimate(estimateId: string): Promise<CostEstimate> {
  return request<CostEstimate>(`/api/v1/estimates/${estimateId}`);
}

export async function fetchProjectEstimates(projectId: string): Promise<CostEstimate[]> {
  return request<CostEstimate[]>(`/api/v1/projects/${projectId}/estimates`);
}

export async function fetchBenchmarkRoles(): Promise<RoleOption[]> {
  return request<RoleOption[]>("/api/v1/benchmarks/roles");
}

export async function fetchBenchmarkRates(params: {
  region?: string;
  city?: string;
  role_code?: string;
  rate_type?: string;
  currency?: string;
  include_demo?: boolean;
}): Promise<RegionalRateRecord[]> {
  const qs = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== "") qs.set(k, String(v));
  });
  return request<RegionalRateRecord[]>(`/api/v1/benchmarks/rates?${qs.toString()}`);
}

export interface LlmPricingRecord {
  id: string;
  provider: string;
  model_name: string;
  input_price_per_1m_tokens: number;
  output_price_per_1m_tokens: number;
  currency: string;
  source_name: string;
  source_url: string;
  collection_date: string;
  verification_status: string;
  is_demo: boolean;
}

export async function fetchLlmPricing(): Promise<LlmPricingRecord[]> {
  return request<LlmPricingRecord[]>("/api/v1/benchmarks/llm-pricing");
}

export async function fetchPricingSources(): Promise<PricingSource[]> {
  return request<PricingSource[]>("/api/v1/admin/pricing-sources");
}

export async function fetchDatasets(): Promise<DatasetInventoryRecord[]> {
  return request<DatasetInventoryRecord[]>("/api/v1/admin/datasets");
}

export async function fetchExchangeRates(): Promise<ExchangeRateRecord[]> {
  return request<ExchangeRateRecord[]>("/api/v1/admin/exchange-rates");
}

export async function fetchImportBatches(): Promise<ImportBatchRecord[]> {
  return request<ImportBatchRecord[]>("/api/v1/admin/imports");
}

export async function uploadCsvImport(formData: FormData): Promise<ImportBatchRecord> {
  const res = await apiFetch("/api/v1/admin/imports/csv", {
    method: "POST",
    body: formData,
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body?.detail || `Import failed (${res.status})`);
  }
  return res.json() as Promise<ImportBatchRecord>;
}

export async function rollbackImportBatch(batchId: string): Promise<ImportBatchRecord> {
  return request<ImportBatchRecord>(`/api/v1/admin/imports/${batchId}/rollback`, {
    method: "POST",
  });
}

export async function rollbackCompanyImportBatch(batchId: string): Promise<ImportBatchRecord> {
  return request<ImportBatchRecord>(`/api/v1/admin/companies/imports/${batchId}/rollback`, {
    method: "POST",
  });
}

export interface VendorQuoteStagingRecord {
  id: string;
  quote_reference: string;
  vendor_fingerprint: string;
  role_code: string;
  region: string;
  city: string | null;
  rate_type: string;
  currency: string;
  hourly_rate: number;
  collection_date: string;
  consent_flag: boolean;
  review_status: string;
}

export async function fetchVendorQuoteStaging(): Promise<VendorQuoteStagingRecord[]> {
  return request<VendorQuoteStagingRecord[]>("/api/v1/admin/vendor-quote-staging");
}

export async function reviewVendorQuoteStaging(
  stagingIds: string[],
  action: "approve" | "reject",
  dryRun = false
): Promise<{ action: string; updated: number; buckets: Array<Record<string, unknown>> }> {
  return request(`/api/v1/admin/vendor-quote-staging/review`, {
    method: "POST",
    body: JSON.stringify({ staging_ids: stagingIds, action, dry_run: dryRun }),
  });
}

export interface RefreshStatusRecord {
  exchange_rates_last_updated: string | null;
  exchange_rates_count: number;
  cloud_pricing_last_updated: string | null;
  cloud_pricing_count: number;
}

export async function fetchRefreshStatus(): Promise<RefreshStatusRecord> {
  return request<RefreshStatusRecord>("/api/v1/admin/refresh-status");
}

export async function triggerEcbRefresh(): Promise<{ ecb_date: string; inserted: number }> {
  return request("/api/v1/admin/refresh/exchange-rates", { method: "POST" });
}

export async function triggerCloudRefresh(): Promise<{ collection_date: string; upserted: number }> {
  return request("/api/v1/admin/refresh/cloud-pricing", { method: "POST" });
}

export async function createProjectRecord(payload: {
  name: string;
  description?: string;
  category?: string;
  target_country?: string;
  target_city?: string;
  currency?: string;
}): Promise<Project> {
  return request<Project>("/api/v1/projects", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function analyzeProjectRequirements(
  projectId: string,
  payload: { description: string; answers?: Record<string, string>; provider?: string }
): Promise<ProjectRequirement> {
  return request<ProjectRequirement>(`/api/v1/projects/${projectId}/analyze`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function fetchProjectRequirements(projectId: string): Promise<ProjectRequirement> {
  return request<ProjectRequirement>(`/api/v1/projects/${projectId}/requirements`);
}

export async function updateProjectRequirements(
  projectId: string,
  payload: Partial<ProjectRequirement>
): Promise<ProjectRequirement> {
  return request<ProjectRequirement>(`/api/v1/projects/${projectId}/requirements`, {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

export async function generateOrSaveScope(
  projectId: string,
  payload: { regenerate_from_requirements: boolean; tasks?: ScopeTask[] }
): Promise<ScopeBreakdown> {
  return request<ScopeBreakdown>(`/api/v1/projects/${projectId}/scope`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function fetchProjectScope(projectId: string): Promise<ScopeBreakdown> {
  return request<ScopeBreakdown>(`/api/v1/projects/${projectId}/scope`);
}

export async function fetchCompanies(params: {
  industry?: string;
  service?: string;
  technology?: string;
  country?: string;
  city?: string;
  size?: string;
  category?: string;
  certification?: string;
  budget_max?: number;
  min_experience?: number;
  include_demo?: boolean;
  page?: number;
  page_size?: number;
}): Promise<CompanyListResponse> {
  const qs = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== "") qs.set(k, String(v));
  });
  return request<CompanyListResponse>(`/api/v1/companies?${qs.toString()}`);
}

export async function fetchCompanyProfile(companyId: string): Promise<CompanyDetail> {
  return request<CompanyDetail>(`/api/v1/companies/${companyId}`);
}

export async function compareCompanies(companyIds: string[]): Promise<CompanyDetail[]> {
  return request<CompanyDetail[]>("/api/v1/companies/compare", {
    method: "POST",
    body: JSON.stringify({ company_ids: companyIds }),
  });
}

export async function uploadCompanyCsv(formData: FormData): Promise<ImportBatchRecord> {
  const res = await apiFetch("/api/v1/admin/companies/imports/csv", {
    method: "POST",
    body: formData,
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body?.detail || `Company import failed (${res.status})`);
  }
  return res.json() as Promise<ImportBatchRecord>;
}

export async function uploadQuotationFile(
  projectId: string,
  formData: FormData
): Promise<QuotationRecord> {
  const res = await apiFetch(`/api/v1/projects/${projectId}/quotations/upload`, {
    method: "POST",
    body: formData,
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body?.detail || `Quotation upload failed (${res.status})`);
  }
  return res.json() as Promise<QuotationRecord>;
}

export async function createManualQuotation(
  projectId: string,
  payload: Partial<QuotationRecord>
): Promise<QuotationRecord> {
  return request<QuotationRecord>(`/api/v1/projects/${projectId}/quotations/manual`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function fetchProjectQuotations(projectId: string): Promise<QuotationRecord[]> {
  return request<QuotationRecord[]>(`/api/v1/projects/${projectId}/quotations`);
}

export async function fetchQuotation(quotationId: string): Promise<QuotationRecord> {
  return request<QuotationRecord>(`/api/v1/quotations/${quotationId}`);
}

export async function updateQuotation(
  quotationId: string,
  payload: Partial<QuotationRecord>
): Promise<QuotationRecord> {
  return request<QuotationRecord>(`/api/v1/quotations/${quotationId}`, {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

export async function compareQuotation(
  quotationId: string,
  estimateId?: string
): Promise<QuotationRecord> {
  return request<QuotationRecord>(`/api/v1/quotations/${quotationId}/compare`, {
    method: "POST",
    body: JSON.stringify({ estimate_id: estimateId || null }),
  });
}

export async function fetchProjectRisks(projectId: string): Promise<RiskFinding[]> {
  return request<RiskFinding[]>(`/api/v1/projects/${projectId}/risks`);
}

export async function fetchConversations(): Promise<ConversationItem[]> {
  return request<ConversationItem[]>("/api/v1/conversations");
}

export async function createConversation(payload: {
  title?: string;
  project_id?: string | null;
  llm_consent_given?: boolean;
}): Promise<ConversationItem> {
  return request<ConversationItem>("/api/v1/conversations", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function fetchConversationDetail(id: string): Promise<ConversationDetail> {
  return request<ConversationDetail>(`/api/v1/conversations/${id}`);
}

export async function deleteConversation(id: string): Promise<void> {
  const res = await apiFetch(`/api/v1/conversations/${id}`, {
    method: "DELETE",
  });
  if (!res.ok) throw new Error(`Delete failed (${res.status})`);
}

export async function attachQuotationInChat(
  conversationId: string,
  formData: FormData
): Promise<ChatMessageItem> {
  const res = await apiFetch(`/api/v1/conversations/${conversationId}/attach`, {
    method: "POST",
    body: formData,
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body?.detail || `Attach failed (${res.status})`);
  }
  return res.json() as Promise<ChatMessageItem>;
}

export function getApiBase(): string {
  return API_BASE;
}

export async function fetchKnowledgeDocuments(): Promise<KnowledgeDocumentItem[]> {
  return request<KnowledgeDocumentItem[]>("/api/v1/knowledge/documents");
}

export async function uploadKnowledgeDocument(formData: FormData): Promise<KnowledgeDocumentItem> {
  const res = await apiFetch("/api/v1/admin/knowledge/documents", {
    method: "POST",
    body: formData,
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body?.detail || `Knowledge ingest failed (${res.status})`);
  }
  return res.json() as Promise<KnowledgeDocumentItem>;
}

export async function deleteKnowledgeDocument(docId: string): Promise<void> {
  const res = await apiFetch(`/api/v1/admin/knowledge/documents/${docId}`, {
    method: "DELETE",
  });
  if (!res.ok) throw new Error(`Delete failed (${res.status})`);
}

export async function reindexKnowledgeDocument(docId: string): Promise<KnowledgeDocumentItem> {
  return request<KnowledgeDocumentItem>(`/api/v1/admin/knowledge/documents/${docId}/reindex`, {
    method: "POST",
  });
}

export async function searchKnowledge(
  query: string,
  topK = 5
): Promise<KnowledgeSearchResult> {
  return request<KnowledgeSearchResult>("/api/v1/knowledge/search", {
    method: "POST",
    body: JSON.stringify({ query, top_k: topK }),
  });
}

export async function fetchDashboardSummary(): Promise<DashboardSummary> {
  return request<DashboardSummary>("/api/v1/dashboard/summary");
}

export async function fetchProject(projectId: string): Promise<Project> {
  return request<Project>(`/api/v1/projects/${projectId}`);
}

export async function fetchSimilarProjects(projectId: string): Promise<SimilarProjectItem[]> {
  return request<SimilarProjectItem[]>(`/api/v1/projects/${projectId}/similar`);
}

export async function fetchProjectReports(projectId: string): Promise<ProjectReportItem[]> {
  return request<ProjectReportItem[]>(`/api/v1/projects/${projectId}/reports`);
}

export async function generateProjectReport(
  projectId: string,
  format: "pdf" | "excel",
  estimateId?: string
): Promise<ProjectReportItem> {
  return request<ProjectReportItem>(`/api/v1/projects/${projectId}/reports/${format}`, {
    method: "POST",
    body: JSON.stringify(estimateId ? { estimate_id: estimateId } : {}),
  });
}

export async function downloadProjectReport(reportId: string, filename: string): Promise<void> {
  const res = await apiFetch(`/api/v1/reports/${reportId}/download`);
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body?.detail || `Download failed (${res.status})`);
  }
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  try {
    document.body.appendChild(anchor);
    anchor.click();
  } finally {
    anchor.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
}

export async function updateMyProfile(payload: {
  full_name?: string;
  llm_consent_default?: boolean;
  default_region?: string;
  default_city?: string;
  default_rate_type?: string;
}): Promise<User> {
  return request<User>("/api/v1/auth/me", {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export async function changeMyPassword(
  current_password: string,
  new_password: string
): Promise<{ status: string }> {
  return request<{ status: string }>("/api/v1/auth/change-password", {
    method: "POST",
    body: JSON.stringify({ current_password, new_password }),
  });
}

export async function fetchOrgUsers(): Promise<User[]> {
  return request<User[]>("/api/v1/organizations/users");
}

export async function updateOrgUserRole(
  userId: string,
  role: User["role"]
): Promise<User> {
  return request<User>(`/api/v1/organizations/users/${userId}/role`, {
    method: "PATCH",
    body: JSON.stringify({ role }),
  });
}

export async function fetchAuditLogs(params?: {
  action?: string;
  user_id?: string;
  date_from?: string;
  date_to?: string;
  limit?: number;
}): Promise<AuditLogItem[]> {
  const qs = new URLSearchParams();
  if (params?.action) qs.set("action", params.action);
  if (params?.user_id) qs.set("user_id", params.user_id);
  if (params?.date_from) qs.set("date_from", params.date_from);
  if (params?.date_to) qs.set("date_to", params.date_to);
  if (params?.limit) qs.set("limit", String(params.limit));
  const suffix = qs.toString() ? `?${qs.toString()}` : "";
  return request<AuditLogItem[]>(`/api/v1/audit-logs${suffix}`);
}

export async function fetchAdminOverview(): Promise<AdminOverviewResponse> {
  return request<AdminOverviewResponse>("/api/v1/admin/overview");
}

export interface ChatTelemetrySummary {
  total_turns: number;
  avg_latency_ms: number;
  guard_trigger_count: number;
  fallback_count: number;
  fallback_rate: number;
  error_count: number;
  error_rate: number;
  token_usage: {
    prompt_token_count: number;
    candidates_token_count: number;
    total_token_count: number;
  };
  by_provider: Record<string, number>;
}

export async function fetchChatTelemetrySummary(): Promise<ChatTelemetrySummary> {
  return request<ChatTelemetrySummary>("/api/v1/admin/chat-telemetry");
}

export interface CollectorStatusRecord {
  collector: string;
  last_run_at: string | null;
  status: string;
  dry_run: boolean;
  rows_imported: number;
  rows_failed: number;
  skipped_reason: string | null;
  staging_csv: string | null;
}

export async function fetchCollectorStatuses(): Promise<CollectorStatusRecord[]> {
  const res = await request<{ collectors: CollectorStatusRecord[] }>("/api/v1/admin/collectors/status");
  return res.collectors;
}

export async function runAdminCollector(
  collector: string,
  dryRun = true
): Promise<CollectorStatusRecord> {
  return request<CollectorStatusRecord>("/api/v1/admin/collectors/run", {
    method: "POST",
    body: JSON.stringify({ collector, dry_run: dryRun }),
  });
}
