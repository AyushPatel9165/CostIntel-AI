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

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const TOKEN_KEY = "costintel_access_token";

export function getStoredToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(TOKEN_KEY);
}

export function setStoredToken(token: string): void {
  if (typeof window !== "undefined") {
    window.localStorage.setItem(TOKEN_KEY, token);
  }
}

export function clearStoredToken(): void {
  if (typeof window !== "undefined") {
    window.localStorage.removeItem(TOKEN_KEY);
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string> | undefined),
  };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      if (data?.detail) {
        message = typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail);
      }
    } catch {
      // ignore non-JSON error body
    }
    throw new Error(message);
  }

  return res.json() as Promise<T>;
}

export async function loginUser(email: string, password: string): Promise<AuthResponse> {
  return request<AuthResponse>("/api/v1/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
}

export async function registerUser(payload: {
  email: string;
  password: string;
  full_name: string;
  organization_name: string;
  country: string;
  city?: string;
}): Promise<AuthResponse> {
  return request<AuthResponse>("/api/v1/auth/register", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function fetchMe(): Promise<{ user: User; organization: Organization }> {
  return request<{ user: User; organization: Organization }>("/api/v1/auth/me");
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
  const token = getStoredToken();
  const res = await fetch(`${API_BASE}/api/v1/admin/imports/csv`, {
    method: "POST",
    headers: token ? { Authorization: `Bearer ${token}` } : {},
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
  category?: string;
  certification?: string;
  include_demo?: boolean;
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
  const token = getStoredToken();
  const res = await fetch(`${API_BASE}/api/v1/admin/companies/imports/csv`, {
    method: "POST",
    headers: token ? { Authorization: `Bearer ${token}` } : {},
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
  const token = getStoredToken();
  const res = await fetch(`${API_BASE}/api/v1/projects/${projectId}/quotations/upload`, {
    method: "POST",
    headers: token ? { Authorization: `Bearer ${token}` } : {},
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
  const token = getStoredToken();
  const res = await fetch(`${API_BASE}/api/v1/conversations/${id}`, {
    method: "DELETE",
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (!res.ok) throw new Error(`Delete failed (${res.status})`);
}

export async function attachQuotationInChat(
  conversationId: string,
  formData: FormData
): Promise<ChatMessageItem> {
  const token = getStoredToken();
  const res = await fetch(`${API_BASE}/api/v1/conversations/${conversationId}/attach`, {
    method: "POST",
    headers: token ? { Authorization: `Bearer ${token}` } : {},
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
