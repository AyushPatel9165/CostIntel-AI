# CostIntel AI API and UI Rebuild Reference

Source-grounded summary of the checked-in Next.js 15 frontend and FastAPI backend. Placeholder response values in section 12 are fake. No secrets or environment values are included.

## 1. API ENDPOINTS

All paths are under `/api/v1`. Auth: Public or Any = all authenticated roles (`owner`, `admin`, `analyst`, `member`, `viewer`). Write = `owner`, `admin`, `analyst`, `member`. Admin = `owner`, `admin`. Protected mutations using cookies require `X-CSRF-Token`; bearer-auth fallback does not require that cookie CSRF check.

| Method | Full path | Purpose | Auth | Role/permission | Parameters | Request body | Response | Errors |
|---|---|---|---|---|---|---|---|---|
| `GET` | `/api/v1/health` | Verify API/database health | No | Public | - | - | 200 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `POST` | `/api/v1/auth/register` | Register organization and initial owner account | No | Public | - | RegisterRequest | 201, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `POST` | `/api/v1/auth/login` | Authenticate and issue access/CSRF credentials | No | Public | - | LoginRequest | 200, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `POST` | `/api/v1/auth/logout` | Audit logout and clear auth cookies | Yes | Any authenticated role | - | - | 200 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `GET` | `/api/v1/auth/me` | Get or update the authenticated user profile and organization | Yes | Any authenticated role | - | - | 200 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `PATCH` | `/api/v1/auth/me` | Get or update the authenticated user profile and organization | Yes | Any authenticated role | - | UserProfileUpdateRequest | 200, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `POST` | `/api/v1/auth/change-password` | Change authenticated user password | Yes | Any authenticated role | - | PasswordChangeRequest | 200, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `GET` | `/api/v1/organizations/current` | Get caller organization | Yes | Any authenticated role | - | - | 200 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `GET` | `/api/v1/organizations/users` | List or invite organization users | Yes | Owner/Admin | - | - | 200 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `POST` | `/api/v1/organizations/users` | List or invite organization users | Yes | Owner/Admin | - | InviteUserRequest | 201, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `PATCH` | `/api/v1/organizations/users/{user_id}/role` | Update a same-organization user role | Yes | Owner/Admin | path `user_id` required=True | RoleUpdateRequest | 200, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `GET` | `/api/v1/dashboard/summary` | Return organization-scoped dashboard analytics | Yes | Any authenticated role | - | - | 200 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `GET` | `/api/v1/projects` | List or create organization projects | Yes | Any authenticated role | - | - | 200 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `POST` | `/api/v1/projects` | List or create organization projects | Yes | Owner/Admin/Analyst/Member | - | ProjectCreate | 201, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `GET` | `/api/v1/projects/{project_id}` | Get organization project | Yes | Any authenticated role | path `project_id` required=True | - | 200, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `GET` | `/api/v1/projects/{project_id}/reports` | List or generate project reports | Yes | Any authenticated role | path `project_id` required=True | - | 200, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `POST` | `/api/v1/projects/{project_id}/reports/pdf` | List or generate project reports | Yes | Owner/Admin/Analyst/Member | path `project_id` required=True | Payload | 201, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `POST` | `/api/v1/projects/{project_id}/reports/excel` | List or generate project reports | Yes | Owner/Admin/Analyst/Member | path `project_id` required=True | Payload | 201, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `GET` | `/api/v1/reports/{report_id}/download` | Download private project report | Yes | Any authenticated role | path `report_id` required=True | - | 200, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `POST` | `/api/v1/projects/{project_id}/analyze` | Analyze project description into requirements | Yes | Owner/Admin/Analyst/Member | path `project_id` required=True | AnalyzeProjectRequest | 200, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `GET` | `/api/v1/projects/{project_id}/requirements` | Get or update project requirements | Yes | Any authenticated role | path `project_id` required=True | - | 200, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `PUT` | `/api/v1/projects/{project_id}/requirements` | Get or update project requirements | Yes | Owner/Admin/Analyst/Member | path `project_id` required=True | ProjectRequirementUpdateRequest | 200, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `POST` | `/api/v1/projects/{project_id}/scope` | Generate/save or get project WBS | Yes | Owner/Admin/Analyst/Member | path `project_id` required=True | ScopeUpdateRequest | 200, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `GET` | `/api/v1/projects/{project_id}/scope` | Generate/save or get project WBS | Yes | Any authenticated role | path `project_id` required=True | - | 200, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `POST` | `/api/v1/estimates` | Create deterministic estimate | Yes | Owner/Admin/Analyst/Member | - | EstimateCreateRequest | 201, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `GET` | `/api/v1/estimates/{estimate_id}` | Get organization estimate | Yes | Any authenticated role | path `estimate_id` required=True | - | 200, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `GET` | `/api/v1/projects/{project_id}/estimates` | List project estimates | Yes | Any authenticated role | path `project_id` required=True | - | 200, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `POST` | `/api/v1/projects/{project_id}/quotations/upload` | Upload, validate and extract quotation | Yes | Owner/Admin/Analyst/Member | path `project_id` required=True | Body_upload_quotation_api_v1_projects__project_id__quotations_upload_post | 201, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `POST` | `/api/v1/projects/{project_id}/quotations/manual` | Create manual quotation | Yes | Owner/Admin/Analyst/Member | path `project_id` required=True | QuotationUpdateRequest | 201, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `GET` | `/api/v1/projects/{project_id}/quotations` | List project quotations | Yes | Any authenticated role | path `project_id` required=True | - | 200, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `GET` | `/api/v1/quotations/{quotation_id}` | Get quotation | Yes | Any authenticated role | path `quotation_id` required=True | - | 200, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `PUT` | `/api/v1/quotations/{quotation_id}` | Get quotation | Yes | Owner/Admin/Analyst/Member | path `quotation_id` required=True | QuotationUpdateRequest | 200, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `POST` | `/api/v1/quotations/{quotation_id}/compare` | Compare quotation to independent estimate | Yes | Owner/Admin/Analyst/Member | path `quotation_id` required=True | QuotationCompareRequest | 200, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `GET` | `/api/v1/projects/{project_id}/risks` | List project quotation findings | Yes | Any authenticated role | path `project_id` required=True | - | 200, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `GET` | `/api/v1/documents/{document_id}/download` | Download organization quotation document | Yes | Any authenticated role | path `document_id` required=True | - | 200, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `GET` | `/api/v1/conversations` | List or create caller conversations | Yes | Any authenticated role | - | - | 200 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `POST` | `/api/v1/conversations` | List or create caller conversations | Yes | Owner/Admin/Analyst/Member | - | ConversationCreateRequest | 201, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `GET` | `/api/v1/conversations/{conversation_id}` | Get or delete caller conversation | Yes | Any authenticated role | path `conversation_id` required=True | - | 200, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `DELETE` | `/api/v1/conversations/{conversation_id}` | Get or delete caller conversation | Yes | Owner/Admin/Analyst/Member | path `conversation_id` required=True | - | 204, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `POST` | `/api/v1/conversations/{conversation_id}/messages` | Send chat message; plain JSON or SSE | Yes | Owner/Admin/Analyst/Member | path `conversation_id` required=True; query `stream` required=False | SendMessageRequest | 200, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `POST` | `/api/v1/conversations/{conversation_id}/attach` | Attach/extract quotation in chat | Yes | Owner/Admin/Analyst/Member | path `conversation_id` required=True | Body_attach_quotation_to_chat_api_v1_conversations__conversation_id__attach_post | 200, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `POST` | `/api/v1/admin/knowledge/documents` | Create/ingest knowledge document | Yes | Owner/Admin | - | Body_upload_or_create_knowledge_document_api_v1_admin_knowledge_documents_post | 201, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `POST` | `/api/v1/admin/knowledge/documents/{doc_id}/reindex` | Reindex knowledge document | Yes | Owner/Admin | path `doc_id` required=True | - | 200, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `DELETE` | `/api/v1/admin/knowledge/documents/{doc_id}` | Delete knowledge document | Yes | Owner/Admin | path `doc_id` required=True | - | 204, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `GET` | `/api/v1/knowledge/documents` | List or search knowledge data | Yes | Any authenticated role | - | - | 200 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `POST` | `/api/v1/knowledge/search` | Search authorized knowledge documents | Yes | Any authenticated role | - | KnowledgeSearchRequest | 200, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `GET` | `/api/v1/projects/{project_id}/similar` | Find similar organization projects | Yes | Any authenticated role | path `project_id` required=True | - | 200, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `GET` | `/api/v1/companies` | Discover/filter companies | Yes | Any authenticated role | query `industry` required=False; query `service` required=False; query `technology` required=False; query `country` required=False; query `city` required=False; query `size` required=False; query `certification` required=False; query `category` required=False; query `budget_max` required=False; query `min_experience` required=False; query `include_demo` required=False; query `page` required=False; query `page_size` required=False | - | 200, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `POST` | `/api/v1/companies/compare` | Compare 2-5 companies | Yes | Any authenticated role | - | CompanyCompareRequest | 200, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `GET` | `/api/v1/companies/{company_id}` | Get company profile | Yes | Any authenticated role | path `company_id` required=True | - | 200, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `POST` | `/api/v1/admin/companies` | Admin data management operation | Yes | Owner/Admin | - | CompanyCreateRequest | 201, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `PATCH` | `/api/v1/admin/companies/{company_id}/verify` | Admin data management operation | Yes | Owner/Admin | path `company_id` required=True | CompanyVerifyRequest | 200, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `DELETE` | `/api/v1/admin/companies/{company_id}` | Admin data management operation | Yes | Owner/Admin | path `company_id` required=True | - | 204, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `POST` | `/api/v1/admin/companies/imports/csv` | Admin data management operation | Yes | Owner/Admin | - | Body_import_companies_csv_api_v1_admin_companies_imports_csv_post | 200, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `POST` | `/api/v1/admin/companies/imports/{batch_id}/rollback` | Admin data management operation | Yes | Owner/Admin | path `batch_id` required=True | - | 200, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `GET` | `/api/v1/admin/pricing-sources` | Admin data management operation | Yes | Owner/Admin | - | - | 200 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `POST` | `/api/v1/admin/pricing-sources` | Admin data management operation | Yes | Owner/Admin | - | PricingSourceCreate | 201, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `DELETE` | `/api/v1/admin/pricing-sources/{source_id}` | Admin data management operation | Yes | Owner/Admin | path `source_id` required=True | - | 204, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `GET` | `/api/v1/admin/rates` | Admin data management operation | Yes | Owner/Admin | query `region` required=False; query `rate_type` required=False | - | 200, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `POST` | `/api/v1/admin/rates` | Admin data management operation | Yes | Owner/Admin | - | RegionalRateCreate | 201, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `DELETE` | `/api/v1/admin/rates/{rate_id}` | Admin data management operation | Yes | Owner/Admin | path `rate_id` required=True | - | 204, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `GET` | `/api/v1/admin/exchange-rates` | Admin data management operation | Yes | Owner/Admin | - | - | 200 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `POST` | `/api/v1/admin/exchange-rates` | Admin data management operation | Yes | Owner/Admin | - | ExchangeRateCreate | 201, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `DELETE` | `/api/v1/admin/exchange-rates/{rate_id}` | Admin data management operation | Yes | Owner/Admin | path `rate_id` required=True | - | 204, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `GET` | `/api/v1/admin/datasets` | Admin data management operation | Yes | Owner/Admin | - | - | 200 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `POST` | `/api/v1/admin/datasets` | Admin data management operation | Yes | Owner/Admin | - | DatasetInventoryCreate | 201, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `POST` | `/api/v1/admin/imports/csv` | Admin data management operation | Yes | Owner/Admin | - | Body_upload_csv_import_api_v1_admin_imports_csv_post | 200, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `GET` | `/api/v1/admin/imports` | Admin data management operation | Yes | Owner/Admin | - | - | 200 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `POST` | `/api/v1/admin/imports/{batch_id}/rollback` | Admin data management operation | Yes | Owner/Admin | path `batch_id` required=True | - | 200, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `GET` | `/api/v1/admin/vendor-quote-staging` | Admin data management operation | Yes | Owner/Admin | - | - | 200 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `POST` | `/api/v1/admin/vendor-quote-staging/extract/{quotation_id}` | Admin data management operation | Yes | Owner/Admin | path `quotation_id` required=True | VendorQuoteExtractRequest | 200, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `POST` | `/api/v1/admin/vendor-quote-staging/import-csv` | Admin data management operation | Yes | Owner/Admin | - | Body_import_vendor_quote_csv_api_v1_admin_vendor_quote_staging_import_csv_post | 200, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `POST` | `/api/v1/admin/vendor-quote-staging/review` | Admin data management operation | Yes | Owner/Admin | - | VendorQuoteReviewRequest | 200, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `GET` | `/api/v1/admin/refresh-status` | Admin data management operation | Yes | Owner/Admin | - | - | 200 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `POST` | `/api/v1/admin/refresh/exchange-rates` | Admin data management operation | Yes | Owner/Admin | - | - | 200 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `POST` | `/api/v1/admin/refresh/cloud-pricing` | Admin data management operation | Yes | Owner/Admin | - | - | 200 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `GET` | `/api/v1/admin/overview` | Return admin governance overview | Yes | Owner/Admin | - | - | 200 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `GET` | `/api/v1/benchmarks/roles` | List active developer roles | Yes | Any authenticated role | - | - | 200 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `GET` | `/api/v1/benchmarks/rates` | Explore regional rates | Yes | Any authenticated role | query `region` required=False; query `city` required=False; query `role_code` required=False; query `rate_type` required=False; query `currency` required=False; query `verification_status` required=False; query `include_demo` required=False | - | 200, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `GET` | `/api/v1/benchmarks/sources` | List pricing sources | Yes | Any authenticated role | - | - | 200 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `GET` | `/api/v1/benchmarks/datasets` | List benchmark datasets | Yes | Any authenticated role | - | - | 200 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `GET` | `/api/v1/benchmarks/exchange-rates` | List exchange rates | Yes | Any authenticated role | - | - | 200 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `GET` | `/api/v1/benchmarks/llm-pricing` | List LLM API pricing | Yes | Any authenticated role | - | - | 200 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply
| `GET` | `/api/v1/audit-logs` | List filtered organization audit logs | Yes | Owner/Admin | query `limit` required=False; query `user_id` required=False; query `action` required=False; query `date_from` required=False; query `date_to` required=False | - | 200, 422 | 401/403/422 where applicable; route-specific 404/409/413/503 may apply

Detailed route-specific behavior and route-specific roles are in source files under `backend/app/api/v1/`; exact OpenAPI schemas are available in FastAPI `/docs`. The route list above has every operation from `app.openapi()`.

## 2. DATA TYPES

### Exact frontend TypeScript types/interfaces

#### `frontend/src/types/auth.ts`

```ts
export interface Organization {
  id: string;
  name: string;
  slug: string;
  country: string;
  city: string | null;
  is_active: boolean;
  created_at: string;
}

export interface User {
  id: string;
  organization_id: string;
  email: string;
  full_name: string;
  role: "owner" | "admin" | "analyst" | "member" | "viewer";
  is_active: boolean;
  llm_consent_default: boolean;
  default_region: string;
  default_city: string | null;
  default_rate_type: "employee" | "freelancer" | "agency" | "consulting" | "enterprise";
  created_at: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  csrf_token?: string;
  user: User;
  organization: Organization;
}

export interface Project {
  id: string;
  organization_id: string;
  created_by_user_id: string | null;
  name: string;
  description: string | null;
  category: string;
  target_country: string;
  target_city: string | null;
  currency: string;
  status: string;
  created_at: string;
  updated_at: string;
}
```

#### `frontend/src/types/requirement.ts`

```ts
export interface ProjectRequirement {
  id: string;
  project_id: string;
  organization_id: string;
  category: string;
  business_objective: string | null;
  raw_description: string | null;
  functional_requirements: string[];
  non_functional_requirements: string[];
  modules: string[];
  user_roles: string[];
  integrations: string[];
  security_level: string;
  complexity_level: string;
  data_volume: string;
  performance_requirements: string | null;
  scalability: string | null;
  availability_tier: string;
  deployment_type: string;
  maintenance_requirements: string | null;
  missing_fields: string[];
  follow_up_questions: string[];
  analyzer_provider: string;
  rate_type: string;
  region: string;
  city: string | null;
  currency: string;
  privacy_notice: string | null;
  updated_at: string;
}

export interface ScopeModule {
  id: string;
  name: string;
  complexity: string;
  sort_order: number;
}

export interface ScopeTask {
  id?: string;
  title: string;
  role_code: string;
  complexity: string;
  estimated_hours: number | string;
  risk_allowance_hours: number | string;
  infrastructure_requirement: string | null;
  dependencies: string[];
}

export interface ScopeBreakdown {
  project_id: string;
  modules: ScopeModule[];
  tasks: ScopeTask[];
  hours_source: string;
}
```

#### `frontend/src/types/estimate.ts`

```ts
export interface WbsTaskLine {
  title: string;
  role_code: string;
  role_name: string;
  complexity: string;
  base_hours: number;
  scenario_hours: number;
  risk_allowance_hours: number;
  hourly_rate: number | null;
  line_cost: number | null;
  rate_source: string;
  is_demo: boolean;
  rate_missing: boolean;
  infrastructure_requirement: string;
  dependencies: string[];
}

export interface ScenarioBreakdown {
  scenario: "minimum" | "expected" | "premium";
  hours_factor: number;
  total_hours: number;
  timeline_weeks: number;
  development_cost: number;
  infrastructure_setup: number;
  software_licenses: number;
  third_party_services: number;
  qa_and_testing: number;
  project_management: number;
  deployment: number;
  subtotal_before_contingency: number;
  contingency: number;
  taxable_base: number;
  applicable_taxes: number;
  total_project_cost: number;
  monthly_cloud: number;
  monthly_apis: number;
  monthly_subscriptions: number;
  monthly_monitoring: number;
  monthly_support: number;
  recurring_monthly_cost: number;
  annual_maintenance: number;
  annual_cost: number;
  assumptions: string[];
  wbs_tasks: WbsTaskLine[];
}

export interface ConfigSnapshotEntry {
  value: string;
  unit: string;
  justification: string;
}

export interface CostEstimate {
  id: string;
  project_id: string;
  organization_id: string;
  requirement_id: string | null;
  engine_version: string;
  currency: string;
  region: string;
  city: string | null;
  rate_type: string;
  confidence_level: string;
  data_coverage_pct: string | number;
  uses_demo_rates: boolean;
  missing_rates_count: number;
  warnings: string[];
  scenarios: {
    minimum: ScenarioBreakdown;
    expected: ScenarioBreakdown;
    premium: ScenarioBreakdown;
  };
  config_snapshot: Record<string, ConfigSnapshotEntry>;
  component_sourcing?: Record<string, string>;
  is_partial?: boolean;
  estimate_status?: string;
  missing_roles?: string[];
  rate_type_notice?: string | null;
  created_at: string;
}

export interface EstimateCreatePayload {
  project_id?: string;
  project_name?: string;
  business_objective?: string;
  category: string;
  modules: string[];
  integrations: string[];
  complexity_level: "low" | "medium" | "high" | "enterprise";
  security_level: "standard" | "enhanced" | "regulated";
  data_volume: "low" | "medium" | "high" | "enterprise";
  region: string;
  city?: string;
  rate_type: "employee" | "freelancer" | "agency" | "consulting" | "enterprise";
  currency: string;
}
```

#### `frontend/src/types/quotation.ts`

```ts
export interface QuotationLineItem {
  id?: string;
  title: string;
  category: string;
  amount: number | string;
  currency: string;
  is_recurring: boolean;
  notes?: string | null;
}

export interface RiskFinding {
  id: string;
  quotation_id: string;
  finding_type: string;
  severity: "low" | "medium" | "high";
  confidence: string;
  title: string;
  explanation: string;
  evidence: Record<string, unknown>;
  suggested_question: string;
  created_at: string;
}

export interface QuotationRecord {
  id: string;
  organization_id: string;
  project_id: string;
  document_id: string | null;
  estimate_id: string | null;
  vendor_name: string;
  quoted_amount: number | string | null;
  currency: string;
  scope_summary: string;
  modules: string[];
  timeline_weeks: number | string | null;
  timeline_text: string;
  team_composition: string;
  technology_stack: string[];
  infrastructure: string;
  maintenance_terms: string;
  payment_terms: string;
  exclusions: string[];
  warranty: string;
  support_terms: string;
  recurring_charges: number | string | null;
  recurring_charges_note: string;
  extraction_provider: string;
  llm_consent_given: boolean;
  status: string;
  comparison_summary: Record<string, unknown> | null;
  ocr_status?: string | null;
  line_items: QuotationLineItem[];
  findings: RiskFinding[];
  created_at: string;
  updated_at: string;
}
```

#### `frontend/src/types/company.ts`

```ts
export interface FactorContribution {
  factor: string;
  weight: number;
  raw_score: number | null;
  contribution: number;
  status: "known" | "unknown";
  explanation: string;
}

export interface CompanyServiceItem {
  id: string;
  service_name: string;
  category: string;
  description: string | null;
  provenance_status: string;
  source_url: string;
  retrieved_at: string;
}

export interface CompanyPortfolioItem {
  id: string;
  title: string;
  item_type: string;
  industry: string | null;
  technologies: string[];
  summary: string | null;
  source_url: string;
  retrieved_at: string;
  provenance_status: string;
}

export interface CompanyReviewItem {
  id: string;
  platform: string;
  rating: string | number;
  review_count: number;
  review_date: string;
  source_url: string;
  retrieved_at: string;
  credibility_note: string | null;
  provenance_status: string;
}

export interface CompanyCertificationItem {
  id: string;
  name: string;
  issuer: string | null;
  valid_until: string | null;
  source_url: string;
  retrieved_at: string;
  provenance_status: string;
}

export interface CompanySummary {
  id: string;
  name: string;
  slug: string;
  official_website: string | null;
  country: string;
  city: string | null;
  company_category: string;
  industry_focus: string[];
  technology_specialization: string[];
  public_team_size: string | null;
  years_experience: number | null;
  delivery_model: string | null;
  support_model: string | null;
  public_pricing_min: string | number | null;
  public_pricing_max: string | number | null;
  public_pricing_currency: string | null;
  verification_status: string;
  last_verified_at: string | null;
  is_demo: boolean;
  overall_score: number;
  data_coverage_pct: number;
  factor_contributions: FactorContribution[];
}

export interface CompanyDetail extends CompanySummary {
  headquarters: string | null;
  public_partnerships: string[];
  public_client_references: string[];
  public_pricing_note: string | null;
  public_contact_email: string | null;
  public_contact_phone: string | null;
  source_urls: string[];
  field_provenance: Record<string, { status: string; source_url: string; retrieved_at: string }>;
  services: CompanyServiceItem[];
  portfolio: CompanyPortfolioItem[];
  reviews: CompanyReviewItem[];
  certifications: CompanyCertificationItem[];
  updated_at: string;
}

export interface CompanyListResponse {
  items: CompanySummary[];
  total: number;
  page: number;
  page_size: number;
}
```

#### `frontend/src/types/pricing.ts`

```ts
export interface PricingSource {
  id: string;
  name: string;
  source_type: string;
  source_url: string | null;
  license: string | null;
  region: string;
  currency: string;
  collection_date: string;
  verification_status: string;
  is_demo: boolean;
  notes: string | null;
  created_at: string;
  updated_at: string;
}

export interface RegionalRateRecord {
  id: string;
  role_id: string;
  role_code: string;
  role_name: string;
  source_id: string;
  source_name: string;
  source_url: string | null;
  region: string;
  city: string | null;
  rate_type: string;
  currency: string;
  unit: string;
  hourly_rate: string | number;
  annual_salary: string | number | null;
  collection_date: string | null;
  effective_date: string;
  expires_at: string | null;
  verification_status: string;
  is_demo: boolean;
  updated_at: string;
}

export interface ExchangeRateRecord {
  id: string;
  base_currency: string;
  target_currency: string;
  rate: string | number;
  rate_timestamp: string;
  source_name: string;
  source_url: string | null;
  is_demo: boolean;
  created_at: string;
}

export interface DatasetInventoryRecord {
  id: string;
  name: string;
  dataset_type: string;
  source_url: string | null;
  license: string | null;
  region: string;
  currency: string;
  collection_date: string;
  record_count: number;
  columns: string[];
  target_variable: string | null;
  unit: string;
  missing_values_count: number;
  data_quality_status: string;
  verification_status: string;
  is_demo: boolean;
  raw_file_path: string | null;
  created_at: string;
  updated_at: string;
}

export interface ImportBatchRecord {
  id: string;
  template_type: string;
  original_filename: string;
  stored_file_path: string;
  dry_run: boolean;
  status: string;
  total_rows: number;
  valid_rows: number;
  invalid_rows: number;
  row_errors: Array<{ row_number: number; field: string; error: string }>;
  created_at: string;
}

export interface RoleOption {
  code: string;
  name: string;
  category: string;
}
```

#### `frontend/src/types/chat.ts`

```ts
export interface ChatSource {
  type: string;
  id: string;
  label: string;
  source_url?: string;
  retrieved_at?: string;
  verification_status?: string;
  is_demo?: boolean;
}

export interface ChatMessageItem {
  id: string;
  conversation_id: string;
  role: "user" | "assistant" | "system";
  content: string;
  intent: string | null;
  tool_calls: Array<Record<string, unknown>>;
  sources: ChatSource[];
  cards: {
    estimate_card?: Record<string, unknown>;
    company_cards?: Array<Record<string, unknown>>;
    quotation_card?: Record<string, unknown>;
  };
  created_at: string;
}

export interface ConversationItem {
  id: string;
  organization_id: string;
  user_id: string;
  project_id: string | null;
  title: string;
  llm_consent_given: boolean;
  created_at: string;
  updated_at: string;
}

export interface ConversationDetail extends ConversationItem {
  messages: ChatMessageItem[];
}
```

#### `frontend/src/types/knowledge.ts`

```ts
export interface KnowledgeDocumentItem {
  id: string;
  organization_id: string | null;
  title: string;
  document_type: string;
  source_url: string;
  publisher: string;
  license: string;
  retrieved_at: string;
  verification_status: string;
  visibility: string;
  is_demo: boolean;
  original_filename: string | null;
  ingestion_status: string;
  ingestion_error: string | null;
  chunk_count: number;
  created_at: string;
  updated_at: string;
}

export interface KnowledgeSearchHit {
  document_id: string;
  title: string;
  document_type: string;
  source_url: string;
  publisher: string;
  license: string;
  retrieved_at: string;
  verification_status: string;
  visibility: string;
  is_demo: boolean;
  page_or_section: string | null;
  chunk_text: string;
  score: number;
}

export interface KnowledgeSearchResult {
  found: boolean;
  mode: string;
  semantic_available: boolean;
  message: string;
  hits: KnowledgeSearchHit[];
}
```

#### `frontend/src/types/phase10.ts`

```ts
export interface CurrencyTotalItem {
  currency: string;
  estimate_count: number;
  total_expected_value: string;
  average_expected_cost: string;
  min_expected_cost: string;
  max_expected_cost: string;
  includes_demo_data: boolean;
}

export interface CategoryCostItem {
  category: string;
  currency: string;
  project_count: number;
  estimate_count: number;
  total_expected_cost: string;
  average_expected_cost: string;
}

export interface RegionalComparisonItem {
  region: string;
  city: string | null;
  currency: string;
  estimate_count: number;
  average_expected_cost: string;
  uses_demo_rates: boolean;
}

export interface ComplexityCountItem {
  complexity: string;
  count: number;
}

export interface CompanyComparisonActivity {
  total_companies_in_db: number;
  demo_companies_count: number;
  verified_companies_count: number;
  comparison_events_count: number;
  last_activity_at: string | null;
}

export interface RecentEstimateItem {
  id: string;
  project_id: string;
  project_name: string;
  category: string;
  region: string;
  city: string | null;
  currency: string;
  minimum_total: string;
  expected_total: string;
  premium_total: string;
  confidence_level: string;
  uses_demo_rates: boolean;
  created_at: string;
}

export interface RecentQuotationItem {
  id: string;
  project_id: string;
  project_name: string;
  vendor_name: string;
  quoted_amount: string | null;
  currency: string;
  status: string;
  findings_count: number;
  created_at: string;
}

export interface DashboardSummary {
  is_empty: boolean;
  projects_analyzed: number;
  estimates_count: number;
  quotations_count: number;
  includes_demo_data: boolean;
  currency_totals: CurrencyTotalItem[];
  cost_breakdown_by_category: CategoryCostItem[];
  regional_pricing_comparison: RegionalComparisonItem[];
  complexity_distribution: ComplexityCountItem[];
  company_comparison_activity: CompanyComparisonActivity;
  recent_estimates: RecentEstimateItem[];
  recent_quotations: RecentQuotationItem[];
}

export interface ProjectReportItem {
  id: string;
  organization_id: string;
  project_id: string;
  estimate_id: string | null;
  report_format: "pdf" | "xlsx";
  title: string;
  file_size_bytes: number;
  uses_demo_data: boolean;
  confidence_level: string;
  created_at: string;
}

export interface AuditLogItem {
  id: string;
  organization_id: string | null;
  user_id: string | null;
  action: string;
  resource_type: string;
  resource_id: string | null;
  details: Record<string, unknown> | null;
  ip_address: string | null;
  created_at: string;
}

export interface FreshnessItem {
  category: string;
  name: string;
  verification_status: string;
  is_demo: boolean;
  last_updated: string;
  age_days: number;
  freshness_status: string;
  source_url: string | null;
}

export interface VerificationSummaryBucket {
  domain: string;
  counts: Record<string, number>;
}

export interface AdminOverviewResponse {
  counts: {
    org_users: number;
    org_audit_logs: number;
    pricing_sources: number;
    regional_rates: number;
    companies: number;
    datasets: number;
    knowledge_documents: number;
  };
  data_freshness: FreshnessItem[];
  source_verification_summary: VerificationSummaryBucket[];
  ml_models_status: {
    status: string;
    message: string;
    models: string[];
  };
}
```

### Exact backend Pydantic schemas

#### `backend/app/schemas/auth.py`

```py
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.user import UserRole


class OrganizationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    slug: str
    country: str
    city: Optional[str] = None
    is_active: bool
    created_at: datetime


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    email: EmailStr
    full_name: str
    role: UserRole
    is_active: bool
    llm_consent_default: bool = False
    default_region: str = "India"
    default_city: Optional[str] = None
    default_rate_type: str = "agency"
    created_at: datetime


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=255)
    organization_name: str = Field(min_length=2, max_length=255)
    country: str = Field(default="India", max_length=100)
    city: Optional[str] = Field(default=None, max_length=100)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    csrf_token: str = ""
    user: UserResponse
    organization: OrganizationResponse


class RoleUpdateRequest(BaseModel):
    role: UserRole


class InviteUserRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=255)
    role: UserRole = UserRole.MEMBER


class UserProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=255)
    llm_consent_default: Optional[bool] = None
    default_region: Optional[str] = Field(default=None, min_length=2, max_length=100)
    default_city: Optional[str] = Field(default=None, max_length=100)
    default_rate_type: Optional[str] = Field(
        default=None, pattern="^(employee|freelancer|agency|consulting|enterprise)$"
    )


class PasswordChangeRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)
```

#### `backend/app/schemas/project.py`

```py
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.project import ProjectStatus


class ProjectCreate(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    description: Optional[str] = Field(default=None, max_length=5000)
    category: str = Field(default="Custom Software Development", max_length=120)
    target_country: str = Field(default="India", max_length=100)
    target_city: Optional[str] = Field(default=None, max_length=100)
    currency: str = Field(default="INR", max_length=10)


class ProjectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    created_by_user_id: Optional[UUID] = None
    name: str
    description: Optional[str] = None
    category: str
    target_country: str
    target_city: Optional[str] = None
    currency: str
    status: ProjectStatus
    created_at: datetime
    updated_at: datetime
```

#### `backend/app/schemas/requirement.py`

```py
from datetime import datetime
from decimal import Decimal
from typing import Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class AnalyzeProjectRequest(BaseModel):
    description: str = Field(min_length=5, max_length=15000)
    answers: Optional[Dict[str, str]] = None
    provider: Optional[str] = Field(default=None, pattern="^(gemini|ollama|rules_only)$")


class ProjectRequirementUpdateRequest(BaseModel):
    category: Optional[str] = Field(default=None, min_length=2, max_length=120)
    business_objective: Optional[str] = Field(default=None, max_length=5000)
    functional_requirements: Optional[List[str]] = None
    non_functional_requirements: Optional[List[str]] = None
    modules: Optional[List[str]] = None
    user_roles: Optional[List[str]] = None
    integrations: Optional[List[str]] = None
    security_level: Optional[str] = Field(default=None, max_length=50)
    complexity_level: Optional[str] = Field(default=None, max_length=50)
    data_volume: Optional[str] = Field(default=None, max_length=50)
    performance_requirements: Optional[str] = Field(default=None, max_length=120)
    scalability: Optional[str] = Field(default=None, max_length=120)
    availability_tier: Optional[str] = Field(default=None, max_length=50)
    deployment_type: Optional[str] = Field(default=None, max_length=50)
    maintenance_requirements: Optional[str] = Field(default=None, max_length=255)
    region: Optional[str] = Field(default=None, max_length=100)
    city: Optional[str] = Field(default=None, max_length=100)
    rate_type: Optional[str] = Field(default=None, max_length=50)
    currency: Optional[str] = Field(default=None, max_length=10)


class ProjectRequirementResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID
    organization_id: UUID
    category: str
    business_objective: Optional[str] = None
    raw_description: Optional[str] = None
    functional_requirements: List[str]
    non_functional_requirements: List[str]
    modules: List[str]
    user_roles: List[str]
    integrations: List[str]
    security_level: str
    complexity_level: str
    data_volume: str
    performance_requirements: Optional[str] = None
    scalability: Optional[str] = None
    availability_tier: str
    deployment_type: str
    maintenance_requirements: Optional[str] = None
    missing_fields: List[str]
    follow_up_questions: List[str]
    analyzer_provider: str
    rate_type: str
    region: str
    city: Optional[str] = None
    currency: str
    privacy_notice: Optional[str] = None
    updated_at: datetime


class ScopeTaskItem(BaseModel):
    id: Optional[UUID] = None
    title: str = Field(min_length=2, max_length=255)
    role_code: str = Field(min_length=2, max_length=80)
    complexity: str = Field(default="medium", max_length=50)
    estimated_hours: Optional[Decimal] = Field(default=None, gt=0)
    risk_allowance_hours: Optional[Decimal] = Field(default=None, ge=0)
    infrastructure_requirement: str = Field(default="Standard", max_length=255)
    dependencies: List[str] = Field(default_factory=list)


class ScopeUpdateRequest(BaseModel):
    regenerate_from_requirements: bool = True
    tasks: Optional[List[ScopeTaskItem]] = None


class ScopeModuleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    complexity: str
    sort_order: int


class ScopeTaskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    role_code: str
    complexity: str
    estimated_hours: Decimal
    risk_allowance_hours: Decimal
    infrastructure_requirement: Optional[str] = None
    dependencies: List[str]


class ScopeBreakdownResponse(BaseModel):
    project_id: UUID
    modules: List[ScopeModuleResponse]
    tasks: List[ScopeTaskResponse]
    hours_source: str = "deterministic_wbs_engine"
```

#### `backend/app/schemas/estimate.py`

```py
from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, computed_field


class ExplicitTaskRequest(BaseModel):
    title: str = Field(min_length=2, max_length=255)
    role_code: str = Field(min_length=2, max_length=80)
    estimated_hours: Decimal = Field(gt=0, le=50000)
    complexity: str = Field(default="medium", max_length=50)
    risk_allowance_hours: Decimal = Field(default=Decimal("0.00"), ge=0, le=10000)
    infrastructure_requirement: str = Field(default="Standard", max_length=255)
    dependencies: List[str] = Field(default_factory=list)


class EstimateCreateRequest(BaseModel):
    project_id: Optional[UUID] = None
    project_name: Optional[str] = Field(default=None, min_length=2, max_length=255)
    business_objective: Optional[str] = Field(default=None, max_length=5000)
    category: str = Field(default="Custom Software Development", max_length=120)
    modules: List[str] = Field(default_factory=list)
    integrations: List[str] = Field(default_factory=list)
    complexity_level: str = Field(default="medium", pattern="^(low|medium|high|enterprise)$")
    security_level: str = Field(default="standard", pattern="^(standard|enhanced|regulated)$")
    data_volume: str = Field(default="medium", pattern="^(low|medium|high|enterprise)$")
    availability_tier: str = Field(default="standard", max_length=50)
    deployment_type: str = Field(default="cloud", max_length=50)
    region: str = Field(default="India", max_length=100)
    city: Optional[str] = Field(default="Bengaluru", max_length=100)
    rate_type: str = Field(
        default="agency",
        pattern="^(employee|freelancer|agency|consulting|enterprise)$",
    )
    currency: str = Field(default="INR", max_length=10)
    strict_rates: bool = False
    explicit_tasks: Optional[List[ExplicitTaskRequest]] = None


class EstimateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID
    organization_id: UUID
    requirement_id: Optional[UUID] = None
    engine_version: str
    currency: str
    region: str
    city: Optional[str] = None
    rate_type: str
    confidence_level: str
    data_coverage_pct: Decimal
    uses_demo_rates: bool
    missing_rates_count: int
    warnings: List[str]
    scenarios: Dict[str, Any]
    config_snapshot: Dict[str, Any]
    created_at: datetime

    @computed_field
    @property
    def component_sourcing(self) -> Dict[str, str]:
        wbs = (self.scenarios.get("expected") or {}).get("wbs_tasks") or []
        any_labour_demo = any(bool(t.get("is_demo")) for t in wbs)
        all_missing = len(wbs) > 0 and all(bool(t.get("rate_missing")) for t in wbs)
        labour = "DEMO" if any_labour_demo else ("unavailable" if all_missing else "sourced")

        def _is_demo(*keys: str) -> bool:
            for k in keys:
                just = str((self.config_snapshot.get(k) or {}).get("justification", "")).lower()
                if "demo" in just:
                    return True
            return False

        has_sourced_cloud = "_cloud_pricing_sourced" in self.config_snapshot
        return {
            "labour": labour,
            "infra": (
                "partially sourced"
                if has_sourced_cloud and _is_demo("infra_setup_base_amount")
                else ("DEMO" if _is_demo("infra_setup_base_amount") else "sourced")
            ),
            "licenses": (
                "DEMO"
                if _is_demo("software_licenses_base_amount", "third_party_per_integration_amount")
                else "sourced"
            ),
            "monthly": (
                "partially sourced"
                if has_sourced_cloud
                and _is_demo(
                    "monthly_apis_base_amount",
                    "monthly_subscriptions_base_amount",
                    "monthly_monitoring_base_amount",
                    "monthly_support_base_amount",
                )
                else (
                    "DEMO"
                    if _is_demo(
                        "monthly_cloud_base_amount",
                        "monthly_apis_base_amount",
                        "monthly_subscriptions_base_amount",
                        "monthly_monitoring_base_amount",
                        "monthly_support_base_amount",
                    )
                    else "sourced"
                )
            ),
            "ratios": "assumption",
            "tax_gst": "sourced" if (self.region or "").strip().lower() == "india" else "assumption",
        }

    @computed_field
    @property
    def is_partial(self) -> bool:
        return self.missing_rates_count > 0

    @computed_field
    @property
    def estimate_status(self) -> str:
        return "partial" if self.missing_rates_count > 0 else "complete"

    @computed_field
    @property
    def missing_roles(self) -> List[str]:
        wbs = (self.scenarios.get("expected") or {}).get("wbs_tasks") or []
        return sorted({str(t.get("role_code")) for t in wbs if t.get("rate_missing")})

    @computed_field
    @property
    def rate_type_notice(self) -> Optional[str]:
        if (self.rate_type or "").lower() == "employee":
            return (
                "Employee cost (annual salary converted via documented benefits, overhead, "
                "and utilization) — agency billing rate nahi."
            )
        return None
```

#### `backend/app/schemas/quotation.py`

```py
from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class QuotationLineItemPayload(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    category: str = Field(default="development", max_length=80)
    amount: Decimal = Field(ge=0)
    currency: str = Field(default="INR", max_length=10)
    is_recurring: bool = False
    notes: Optional[str] = None


class QuotationLineItemResponse(QuotationLineItemPayload):
    model_config = ConfigDict(from_attributes=True)

    id: UUID


class RiskFindingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    quotation_id: UUID
    finding_type: str
    severity: str
    confidence: str
    title: str
    explanation: str
    evidence: Dict[str, Any]
    suggested_question: str
    created_at: datetime


class QuotationUpdateRequest(BaseModel):
    vendor_name: Optional[str] = None
    quoted_amount: Optional[Decimal] = None
    currency: Optional[str] = None
    scope_summary: Optional[str] = None
    modules: Optional[List[str]] = None
    timeline_weeks: Optional[Decimal] = None
    timeline_text: Optional[str] = None
    team_composition: Optional[str] = None
    technology_stack: Optional[List[str]] = None
    infrastructure: Optional[str] = None
    maintenance_terms: Optional[str] = None
    payment_terms: Optional[str] = None
    exclusions: Optional[List[str]] = None
    warranty: Optional[str] = None
    support_terms: Optional[str] = None
    recurring_charges: Optional[Decimal] = None
    recurring_charges_note: Optional[str] = None
    line_items: Optional[List[QuotationLineItemPayload]] = None


class QuotationCompareRequest(BaseModel):
    estimate_id: Optional[UUID] = None


class QuotationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    project_id: UUID
    document_id: Optional[UUID] = None
    estimate_id: Optional[UUID] = None
    vendor_name: str
    quoted_amount: Optional[Decimal] = None
    currency: str
    scope_summary: str
    modules: List[str]
    timeline_weeks: Optional[Decimal] = None
    timeline_text: str
    team_composition: str
    technology_stack: List[str]
    infrastructure: str
    maintenance_terms: str
    payment_terms: str
    exclusions: List[str]
    warranty: str
    support_terms: str
    recurring_charges: Optional[Decimal] = None
    recurring_charges_note: str
    extraction_provider: str
    llm_consent_given: bool
    status: str
    comparison_summary: Optional[Dict[str, Any]] = None
    ocr_status: Optional[str] = None
    line_items: List[QuotationLineItemResponse] = Field(default_factory=list)
    findings: List[RiskFindingResponse] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
```

#### `backend/app/schemas/company.py`

```py
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class FactorContributionSchema(BaseModel):
    factor: str
    weight: float
    raw_score: Optional[float] = None
    contribution: float
    status: str
    explanation: str


class CompanyServiceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    service_name: str
    category: str
    description: Optional[str] = None
    provenance_status: str
    source_url: str
    retrieved_at: date


class CompanyPortfolioResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    item_type: str
    industry: Optional[str] = None
    technologies: List[str]
    summary: Optional[str] = None
    source_url: str
    retrieved_at: date
    provenance_status: str


class CompanyReviewResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    platform: str
    rating: Decimal
    review_count: int
    review_date: date
    source_url: str
    retrieved_at: date
    credibility_note: Optional[str] = None
    provenance_status: str


class CompanyCertificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    issuer: Optional[str] = None
    valid_until: Optional[date] = None
    source_url: str
    retrieved_at: date
    provenance_status: str


class CompanySummaryResponse(BaseModel):
    id: UUID
    name: str
    slug: str
    official_website: Optional[str] = None
    country: str
    city: Optional[str] = None
    company_category: str
    industry_focus: List[str]
    technology_specialization: List[str]
    public_team_size: Optional[str] = None
    years_experience: Optional[int] = None
    delivery_model: Optional[str] = None
    support_model: Optional[str] = None
    public_pricing_min: Optional[Decimal] = None
    public_pricing_max: Optional[Decimal] = None
    public_pricing_currency: Optional[str] = None
    verification_status: str
    last_verified_at: Optional[date] = None
    is_demo: bool
    overall_score: float
    data_coverage_pct: float
    factor_contributions: List[FactorContributionSchema]


class CompanyDetailResponse(CompanySummaryResponse):
    headquarters: Optional[str] = None
    public_partnerships: List[str]
    public_client_references: List[str]
    public_pricing_note: Optional[str] = None
    public_contact_email: Optional[str] = None
    public_contact_phone: Optional[str] = None
    source_urls: List[str]
    field_provenance: Dict[str, Any]
    services: List[CompanyServiceResponse]
    portfolio: List[CompanyPortfolioResponse]
    reviews: List[CompanyReviewResponse]
    certifications: List[CompanyCertificationResponse]
    updated_at: datetime


class CompanyListResponse(BaseModel):
    items: List[CompanySummaryResponse]
    total: int
    page: int
    page_size: int


class CompanyCompareRequest(BaseModel):
    company_ids: List[UUID] = Field(min_length=2, max_length=5)
    target_technology: Optional[str] = None
    target_category: Optional[str] = None
    target_country: Optional[str] = None
    target_city: Optional[str] = None


class CompanyCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    official_website: Optional[str] = None
    country: str = Field(min_length=2, max_length=100)
    city: Optional[str] = None
    company_category: str = Field(min_length=2, max_length=120)
    industry_focus: List[str] = Field(default_factory=list)
    technology_specialization: List[str] = Field(default_factory=list)
    public_team_size: Optional[str] = None
    years_experience: Optional[int] = Field(default=None, ge=0, le=200)
    delivery_model: Optional[str] = None
    support_model: Optional[str] = None
    source_url: str = Field(min_length=4, max_length=500)
    retrieved_at: date
    provenance_status: str = Field(
        default="self_reported",
        pattern="^(verified|self_reported|third_party|estimated|unavailable)$",
    )
    is_demo: bool = False


class CompanyVerifyRequest(BaseModel):
    verification_status: str = Field(
        pattern="^(verified|self_reported|third_party|estimated|unavailable)$"
    )
    evidence_url: Optional[str] = None
    notes: Optional[str] = None
```

#### `backend/app/schemas/pricing_data.py`

```py
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

SUPPORTED_CURRENCIES = {"INR", "USD", "GBP", "EUR", "AED", "CAD", "AUD"}
SUPPORTED_REGIONS = {
    "India",
    "United States",
    "United Kingdom",
    "Europe",
    "UAE",
    "Canada",
    "Australia",
    "Global",
}
REGION_ALIASES = {
    "US": "United States",
    "USA": "United States",
    "UK": "United Kingdom",
}
INDIA_CITIES = {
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
    "Other",
    "Other cities",
}
VERIFICATION_STATUSES = {"verified", "self_reported", "third_party", "estimated", "unverified"}


def normalize_region(value: str) -> str:
    cleaned = value.strip()
    return REGION_ALIASES.get(cleaned.upper(), cleaned)


class PricingSourceCreate(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    source_type: str = Field(default="public_benchmark", max_length=80)
    source_url: Optional[str] = Field(default=None, max_length=500)
    license: Optional[str] = Field(default=None, max_length=120)
    region: str = Field(default="Global", max_length=100)
    currency: str = Field(default="INR", max_length=10)
    collection_date: date
    verification_status: str = Field(default="verified", max_length=50)
    is_demo: bool = False
    notes: Optional[str] = None

    @field_validator("currency")
    @classmethod
    def check_currency(cls, v: str) -> str:
        c = v.strip().upper()
        if c not in SUPPORTED_CURRENCIES:
            raise ValueError(f"Unsupported currency '{c}'. Allowed: {sorted(SUPPORTED_CURRENCIES)}")
        return c

    @field_validator("verification_status")
    @classmethod
    def check_verif(cls, v: str) -> str:
        s = v.strip().lower()
        if s not in VERIFICATION_STATUSES and s != "demo":
            raise ValueError(f"Invalid verification_status '{s}'")
        return s


class PricingSourceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    source_type: str
    source_url: Optional[str] = None
    license: Optional[str] = None
    region: str
    currency: str
    collection_date: date
    verification_status: str
    is_demo: bool
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class RegionalRateCreate(BaseModel):
    role_code: str = Field(min_length=2, max_length=80)
    source_id: UUID
    region: str
    city: Optional[str] = None
    rate_type: str = Field(pattern="^(employee|freelancer|agency|consulting|enterprise)$")
    currency: str
    unit: str = Field(default="hourly", pattern="^(hourly|annual)$")
    hourly_rate: Optional[Decimal] = Field(default=None, gt=0)
    annual_salary: Optional[Decimal] = Field(default=None, gt=0)
    collection_date: date
    effective_date: date
    expires_at: Optional[date] = None
    verification_status: str = Field(default="verified")
    is_demo: bool = False

    @field_validator("region")
    @classmethod
    def check_region(cls, v: str) -> str:
        norm = normalize_region(v)
        if norm not in SUPPORTED_REGIONS:
            raise ValueError(f"Unsupported region '{norm}'")
        return norm

    @field_validator("currency")
    @classmethod
    def check_currency(cls, v: str) -> str:
        c = v.strip().upper()
        if c not in SUPPORTED_CURRENCIES:
            raise ValueError(f"Unsupported currency '{c}'")
        return c

    @field_validator("verification_status")
    @classmethod
    def check_verif(cls, v: str) -> str:
        s = v.strip().lower()
        if s not in VERIFICATION_STATUSES:
            raise ValueError(f"verification_status must be one of {sorted(VERIFICATION_STATUSES)}")
        return s


class RegionalRateResponse(BaseModel):
    id: UUID
    role_id: UUID
    role_code: str
    role_name: str
    source_id: UUID
    source_name: str
    source_url: Optional[str] = None
    region: str
    city: Optional[str] = None
    rate_type: str
    currency: str
    unit: str
    hourly_rate: Decimal
    annual_salary: Optional[Decimal] = None
    collection_date: Optional[date] = None
    effective_date: date
    expires_at: Optional[date] = None
    verification_status: str
    is_demo: bool
    updated_at: datetime


class ExchangeRateCreate(BaseModel):
    base_currency: str
    target_currency: str
    rate: Decimal = Field(gt=0)
    rate_timestamp: datetime
    source_name: str = Field(min_length=2, max_length=255)
    source_url: Optional[str] = Field(default=None, max_length=500)
    is_demo: bool = False

    @field_validator("base_currency", "target_currency")
    @classmethod
    def check_curr(cls, v: str) -> str:
        c = v.strip().upper()
        if c not in SUPPORTED_CURRENCIES:
            raise ValueError(f"Unsupported currency '{c}'")
        return c


class ExchangeRateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    base_currency: str
    target_currency: str
    rate: Decimal
    rate_timestamp: datetime
    source_name: str
    source_url: Optional[str] = None
    is_demo: bool
    created_at: datetime


class DatasetInventoryCreate(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    dataset_type: str = Field(min_length=2, max_length=80)
    source_url: Optional[str] = Field(default=None, max_length=500)
    license: Optional[str] = Field(default=None, max_length=120)
    region: str = Field(default="Global", max_length=100)
    currency: str = Field(default="INR", max_length=10)
    collection_date: date
    record_count: int = Field(ge=0)
    columns: List[str] = Field(default_factory=list)
    target_variable: Optional[str] = Field(default=None, max_length=120)
    unit: str = Field(default="hourly", max_length=60)
    missing_values_count: int = Field(default=0, ge=0)
    data_quality_status: str = Field(default="clean", max_length=50)
    verification_status: str = Field(default="verified", max_length=50)
    is_demo: bool = False
    notes: Optional[str] = None


class DatasetInventoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    dataset_type: str
    source_url: Optional[str] = None
    license: Optional[str] = None
    region: str
    currency: str
    collection_date: date
    record_count: int
    columns: List[str]
    target_variable: Optional[str] = None
    unit: str
    missing_values_count: int
    data_quality_status: str
    verification_status: str
    is_demo: bool
    raw_file_path: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class ImportRowError(BaseModel):
    row_number: int
    field: str
    error: str


class ImportBatchResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    template_type: str
    original_filename: str
    stored_file_path: str
    dry_run: bool
    status: str
    total_rows: int
    valid_rows: int
    invalid_rows: int
    row_errors: List[Dict[str, Any]]
    created_at: datetime
```

#### `backend/app/schemas/chat.py`

```py
from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ConversationCreateRequest(BaseModel):
    title: Optional[str] = Field(default=None, max_length=255)
    project_id: Optional[UUID] = None
    llm_consent_given: bool = False


class ChatMessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    conversation_id: UUID
    role: str
    content: str
    intent: Optional[str] = None
    tool_calls: List[Dict[str, Any]]
    sources: List[Dict[str, Any]]
    cards: Dict[str, Any]
    created_at: datetime


class ConversationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    user_id: UUID
    project_id: Optional[UUID] = None
    title: str
    llm_consent_given: bool
    created_at: datetime
    updated_at: datetime


class ConversationDetailResponse(ConversationResponse):
    messages: List[ChatMessageResponse] = Field(default_factory=list)


class SendMessageRequest(BaseModel):
    content: str = Field(min_length=1, max_length=10000)
    llm_consent_given: Optional[bool] = None
```

#### `backend/app/schemas/knowledge.py`

```py
from datetime import date, datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class KnowledgeDocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: Optional[UUID] = None
    title: str
    document_type: str
    source_url: str
    publisher: str
    license: str
    retrieved_at: date
    verification_status: str
    visibility: str
    is_demo: bool
    original_filename: Optional[str] = None
    ingestion_status: str
    ingestion_error: Optional[str] = None
    chunk_count: int
    created_at: datetime
    updated_at: datetime


class KnowledgeSearchRequest(BaseModel):
    query: str = Field(min_length=2, max_length=1000)
    top_k: int = Field(default=5, ge=1, le=20)
    verification_status: Optional[str] = None
    document_type: Optional[str] = None


class KnowledgeHitResponse(BaseModel):
    document_id: str
    title: str
    document_type: str
    source_url: str
    publisher: str
    license: str
    retrieved_at: str
    verification_status: str
    visibility: str
    is_demo: bool
    page_or_section: Optional[str] = None
    chunk_text: str
    score: float


class KnowledgeSearchResponse(BaseModel):
    found: bool
    mode: str
    semantic_available: bool
    message: str
    hits: List[KnowledgeHitResponse]


class SimilarProjectItem(BaseModel):
    project_id: str
    name: str
    category: str
    similarity_score: float
    estimate_id: Optional[str] = None
    currency: str
    expected_cost: Optional[float] = None
```

#### `backend/app/schemas/report.py`

```py
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ReportCreateRequest(BaseModel):
    estimate_id: Optional[UUID] = None


class ProjectReportResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    project_id: UUID
    estimate_id: Optional[UUID] = None
    report_format: str
    title: str
    file_size_bytes: int
    uses_demo_data: bool
    confidence_level: str
    created_at: datetime
```

#### `backend/app/schemas/dashboard.py`

```py
from datetime import datetime
from decimal import Decimal
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel


class CurrencyTotalItem(BaseModel):
    currency: str
    estimate_count: int
    total_expected_value: Decimal
    average_expected_cost: Decimal
    min_expected_cost: Decimal
    max_expected_cost: Decimal
    includes_demo_data: bool


class CategoryCostItem(BaseModel):
    category: str
    currency: str
    project_count: int
    estimate_count: int
    total_expected_cost: Decimal
    average_expected_cost: Decimal


class RegionalComparisonItem(BaseModel):
    region: str
    city: Optional[str] = None
    currency: str
    estimate_count: int
    average_expected_cost: Decimal
    uses_demo_rates: bool


class ComplexityCountItem(BaseModel):
    complexity: str
    count: int


class CompanyComparisonActivity(BaseModel):
    total_companies_in_db: int
    demo_companies_count: int
    verified_companies_count: int
    comparison_events_count: int
    last_activity_at: Optional[datetime] = None


class RecentEstimateItem(BaseModel):
    id: UUID
    project_id: UUID
    project_name: str
    category: str
    region: str
    city: Optional[str] = None
    currency: str
    minimum_total: Decimal
    expected_total: Decimal
    premium_total: Decimal
    confidence_level: str
    uses_demo_rates: bool
    created_at: datetime


class RecentQuotationItem(BaseModel):
    id: UUID
    project_id: UUID
    project_name: str
    vendor_name: str
    quoted_amount: Optional[Decimal] = None
    currency: str
    status: str
    findings_count: int
    created_at: datetime


class DashboardSummaryResponse(BaseModel):
    is_empty: bool
    projects_analyzed: int
    estimates_count: int
    quotations_count: int
    includes_demo_data: bool
    currency_totals: List[CurrencyTotalItem]
    cost_breakdown_by_category: List[CategoryCostItem]
    regional_pricing_comparison: List[RegionalComparisonItem]
    complexity_distribution: List[ComplexityCountItem]
    company_comparison_activity: CompanyComparisonActivity
    recent_estimates: List[RecentEstimateItem]
    recent_quotations: List[RecentQuotationItem]
```

#### `backend/app/schemas/audit_log.py`

```py
from datetime import datetime
from typing import Any, Dict, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class AuditLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: Optional[UUID] = None
    user_id: Optional[UUID] = None
    action: str
    resource_type: str
    resource_id: Optional[str] = None
    details: Optional[Dict[str, Any]] = None
    ip_address: Optional[str] = None
    created_at: datetime
```

#### `backend/app/schemas/admin.py`

```py
from datetime import date
from typing import Dict, List, Optional

from pydantic import BaseModel


class FreshnessItem(BaseModel):
    category: str
    name: str
    verification_status: str
    is_demo: bool
    last_updated: date
    age_days: int
    freshness_status: str
    source_url: Optional[str] = None


class VerificationSummaryBucket(BaseModel):
    domain: str
    counts: Dict[str, int]


class MlModelsStatus(BaseModel):
    status: str
    message: str
    models: List[str]


class AdminCounts(BaseModel):
    org_users: int
    org_audit_logs: int
    pricing_sources: int
    regional_rates: int
    companies: int
    datasets: int
    knowledge_documents: int


class AdminOverviewResponse(BaseModel):
    counts: AdminCounts
    data_freshness: List[FreshnessItem]
    source_verification_summary: List[VerificationSummaryBucket]
    ml_models_status: MlModelsStatus
```

### Exact enums and literals

- User roles: `owner`, `admin`, `analyst`, `member`, `viewer`.
- Project statuses: `draft`, `scoped`, `estimated`, `archived`.
- Rate types: `employee`, `freelancer`, `agency`, `consulting`, `enterprise`.
- Analysis providers: `gemini`, `ollama`, `rules_only`.
- Estimate complexity: `low`, `medium`, `high`, `enterprise`; security: `standard`, `enhanced`, `regulated`; data volume: `low`, `medium`, `high`, `enterprise`.
- LLM analysis literals also allow `unknown` for complexity, security, and data volume in `app/llm/schemas.py`.
- Scenario names: `minimum`, `expected`, `premium`.
- Risk severity in frontend type: `low`, `medium`, `high`.
- Chat roles: `user`, `assistant`, `system`.
- Report format frontend union: `pdf`, `xlsx`; report API function format: `pdf`, `excel`.
- Company verification/provenance: `verified`, `self_reported`, `third_party`, `estimated`, `unavailable`.
- Knowledge visibility: `global`, `org_private`; knowledge verification: `verified`, `self_reported`, `third_party`, `estimated`.
- Portfolio CSV item type: `portfolio`, `case_study`.

## 3. AUTHENTICATION

- Registration: `POST /api/v1/auth/register` creates an organization and initial `owner`; body `RegisterRequest`; returns `TokenResponse`.
- Login: `POST /api/v1/auth/login`; body `LoginRequest`; returns `TokenResponse`.
- Both set the HTTP-only auth cookie and readable CSRF cookie. JSON also contains `access_token` and `csrf_token` for the response contract.
- The frontend uses `credentials: "include"`, reads/holds the CSRF token, and sends `X-CSRF-Token` on unsafe methods. It does not persist the token in local storage and has no refresh-token implementation.
- Bearer fallback is supported by backend; frontend API functions use cookies.
- `GET /api/v1/auth/me` returns `{user, organization, csrf_token}`.
- `POST /api/v1/auth/logout` clears auth/CSRF cookies.
- No refresh endpoint or refresh-token behavior: **Not implemented**.

Public API client functions and signatures, copied from `frontend/src/lib/api.ts`:

### API client public functions/signatures

- `getCsrfToken(): string | null`
- `setCsrfToken(token: string | null): void`
- `apiFetch(path: string, options: RequestInit = {}): Promise<Response>`
- `loginUser(email: string, password: string): Promise<AuthResponse>`
- `registerUser(payload: { email: string; password: string; full_name: string; organization_name: string; country: string; city?: string; }): Promise<AuthResponse>`
- `logoutUser(): Promise<void>`
- `fetchMe(): Promise<{ user: User; organization: Organization; csrf_token?: string }>`
- `fetchProjects(): Promise<Project[]>`
- `createEstimate(payload: EstimateCreatePayload): Promise<CostEstimate>`
- `fetchEstimate(estimateId: string): Promise<CostEstimate>`
- `fetchProjectEstimates(projectId: string): Promise<CostEstimate[]>`
- `fetchBenchmarkRoles(): Promise<RoleOption[]>`
- `fetchBenchmarkRates(params: { region?: string; city?: string; role_code?: string; rate_type?: string; currency?: string; include_demo?: boolean; }): Promise<RegionalRateRecord[]>`
- `fetchLlmPricing(): Promise<LlmPricingRecord[]>`
- `fetchPricingSources(): Promise<PricingSource[]>`
- `fetchDatasets(): Promise<DatasetInventoryRecord[]>`
- `fetchExchangeRates(): Promise<ExchangeRateRecord[]>`
- `fetchImportBatches(): Promise<ImportBatchRecord[]>`
- `uploadCsvImport(formData: FormData): Promise<ImportBatchRecord>`
- `rollbackImportBatch(batchId: string): Promise<ImportBatchRecord>`
- `fetchVendorQuoteStaging(): Promise<VendorQuoteStagingRecord[]>`
- `reviewVendorQuoteStaging(stagingIds: string[], action: "approve" | "reject"): Promise<{ action: string; updated: number; buckets: Array<Record<string, unknown>> }>`
- `fetchRefreshStatus(): Promise<RefreshStatusRecord>`
- `triggerEcbRefresh(): Promise<{ ecb_date: string; inserted: number }>`
- `triggerCloudRefresh(): Promise<{ collection_date: string; upserted: number }>`
- `createProjectRecord(payload: { name: string; description?: string; category?: string; target_country?: string; target_city?: string; currency?: string; }): Promise<Project>`
- `analyzeProjectRequirements(projectId: string, payload: { description: string; answers?: Record<string, string>; provider?: string }): Promise<ProjectRequirement>`
- `fetchProjectRequirements(projectId: string): Promise<ProjectRequirement>`
- `updateProjectRequirements(projectId: string, payload: Partial<ProjectRequirement>): Promise<ProjectRequirement>`
- `generateOrSaveScope(projectId: string, payload: { regenerate_from_requirements: boolean; tasks?: ScopeTask[] }): Promise<ScopeBreakdown>`
- `fetchProjectScope(projectId: string): Promise<ScopeBreakdown>`
- `fetchCompanies(params: { industry?: string; service?: string; technology?: string; country?: string; city?: string; category?: string; certification?: string; include_demo?: boolean; }): Promise<CompanyListResponse>`
- `fetchCompanyProfile(companyId: string): Promise<CompanyDetail>`
- `compareCompanies(companyIds: string[]): Promise<CompanyDetail[]>`
- `uploadCompanyCsv(formData: FormData): Promise<ImportBatchRecord>`
- `uploadQuotationFile(projectId: string, formData: FormData): Promise<QuotationRecord>`
- `createManualQuotation(projectId: string, payload: Partial<QuotationRecord>): Promise<QuotationRecord>`
- `fetchProjectQuotations(projectId: string): Promise<QuotationRecord[]>`
- `fetchQuotation(quotationId: string): Promise<QuotationRecord>`
- `updateQuotation(quotationId: string, payload: Partial<QuotationRecord>): Promise<QuotationRecord>`
- `compareQuotation(quotationId: string, estimateId?: string): Promise<QuotationRecord>`
- `fetchProjectRisks(projectId: string): Promise<RiskFinding[]>`
- `fetchConversations(): Promise<ConversationItem[]>`
- `createConversation(payload: { title?: string; project_id?: string | null; llm_consent_given?: boolean; }): Promise<ConversationItem>`
- `fetchConversationDetail(id: string): Promise<ConversationDetail>`
- `deleteConversation(id: string): Promise<void>`
- `attachQuotationInChat(conversationId: string, formData: FormData): Promise<ChatMessageItem>`
- `getApiBase(): string`
- `fetchKnowledgeDocuments(): Promise<KnowledgeDocumentItem[]>`
- `uploadKnowledgeDocument(formData: FormData): Promise<KnowledgeDocumentItem>`
- `deleteKnowledgeDocument(docId: string): Promise<void>`
- `searchKnowledge(query: string, topK = 5): Promise<KnowledgeSearchResult>`
- `fetchDashboardSummary(): Promise<DashboardSummary>`
- `fetchProject(projectId: string): Promise<Project>`
- `fetchProjectReports(projectId: string): Promise<ProjectReportItem[]>`
- `generateProjectReport(projectId: string, format: "pdf" | "excel", estimateId?: string): Promise<ProjectReportItem>`
- `downloadProjectReport(reportId: string, filename: string): Promise<void>`
- `updateMyProfile(payload: { full_name?: string; llm_consent_default?: boolean; default_region?: string; default_city?: string; default_rate_type?: string; }): Promise<User>`
- `changeMyPassword(current_password: string, new_password: string): Promise<{ status: string }>`
- `fetchOrgUsers(): Promise<User[]>`
- `updateOrgUserRole(userId: string, role: User["role"]): Promise<User>`
- `fetchAuditLogs(params?: { action?: string; user_id?: string; date_from?: string; date_to?: string; limit?: number; }): Promise<AuditLogItem[]>`
- `fetchAdminOverview(): Promise<AdminOverviewResponse>`

## 4. ROLES AND PERMISSIONS

- Exact roles: `owner`, `admin`, `analyst`, `member`, `viewer`.
- Owner/Admin: organization users/roles, audit logs, admin overview, pricing sources/rates/imports, companies, knowledge and data refresh.
- Owner/Admin/Analyst/Member: project creation/edit/scope/estimation, quotation management/comparison, chat write/attachments, PDF/Excel generation.
- Viewer and every authenticated role: read routes.
- Only owner may assign owner role.
- Organization scoping applies to projects, estimates, quotations, reports, conversations, private knowledge, audit logs and organization users. Conversations are additionally scoped to the owning user.
- Public company and benchmark reads are global.
- Frontend has no middleware/layout auth guard; API dependencies enforce auth and roles.

## 5. FRONTEND ROUTES

| Route | API usage | Access |
|---|---|---|
| `/` | No API call | Public |
| `/login` | `POST /api/v1/auth/login` | Public |
| `/register` | `POST /api/v1/auth/register` | Public |
| `/dashboard` | `GET /auth/me`, `GET /dashboard/summary`, `POST /auth/logout` | Any authenticated; Admin link owner/admin only |
| `/projects` | `GET /projects` | Any authenticated |
| `/projects/new` | `POST /estimates` | Write |
| `/projects/builder` | project, requirements, scope and estimate endpoints | Write |
| `/projects/[id]/scope` | requirements/scope and estimate endpoints | Read any; save/estimate Write |
| `/estimates/[id]` | `GET /estimates/{id}` | Any authenticated |
| `/estimates/[id]/breakdown` | `GET /estimates/{id}` | Any authenticated |
| `/projects/[id]/quotations/upload` | quotation upload/manual endpoints | Write |
| `/projects/[id]/quotations/[qid]` | quotation get/update/compare/list endpoints | Read any; edit/compare Write |
| `/projects/[id]/risks` | `GET /projects/{id}/risks` | Any authenticated |
| `/projects/[id]/reports` | project/report list/generate/download | Read any; generate Write |
| `/companies` | `GET /companies` | Any authenticated |
| `/companies/[id]` | `GET /companies/{id}` | Any authenticated |
| `/companies/compare` | `POST /companies/compare` | Any authenticated |
| `/benchmarks` | role/rate/LLM pricing endpoints | Any authenticated |
| `/data-sources` | knowledge, admin pricing-source and dataset endpoints | Route not role-gated; admin API calls fail for non-admin |
| `/chat` | conversation, message SSE, attach, project endpoints | Chat write requires Write |
| `/chat/history` | `GET /conversations` | Any authenticated |
| `/settings` | auth profile/password endpoints | Own account |
| `/admin` | admin overview/pricing/dataset/import/staging/refresh/audit endpoints | Owner/Admin |
| `/admin/knowledge` | knowledge list/upload/delete | Read Any; ingest/delete Admin |

## 6. FILE UPLOADS

- Quotation/Chat accepted: `.pdf`, `.docx`, `.xlsx`, `.csv`, `.png`, `.jpg`, `.jpeg`.
- Quotation and chat upload max: 10 MiB. Magic bytes, filename, zip-entry (500 max), zip-uncompressed size (50 MiB), and UTF-8 CSV validation apply.
- Quotation upload: `POST /api/v1/projects/{project_id}/quotations/upload`; chat attachment: `POST /api/v1/conversations/{conversation_id}/attach`.
- Upload processing is synchronous. Quotation status names observed: `extracted`, `compared`. OCR statuses: `not_needed`, `completed`, `unavailable`.
- Knowledge ingestion accepted: `.pdf`, `.docx`, `.md`, `.txt` or `content_text`.
- Knowledge ingestion status names: `pending`, `indexed`, `keyword_only`, `failed`; `ingestion_error` contains failure detail.
- There is no polling endpoint or streaming status for uploads/knowledge ingestion.
- OCR unavailable: returns `ocr_status=unavailable` and empty text; fields remain `not found`/null and manual edit is available.
- Knowledge upload maximum size: **Not implemented**.
- CSV pricing import max: 5 MiB. Company/vendor CSV size: **Not implemented**.

## 7. CHAT

- SSE: `POST /api/v1/conversations/{conversation_id}/messages?stream=true`; plain JSON: `stream=false`.
- SSE events: `meta` with intent/sources/cards/title, `token` with text chunks, `done` with complete `ChatMessageResponse`.
- Not WebSocket.
- Attachments are quotation uploads to a conversation linked to a project, not arbitrary file attachments.
- Message role/citation/cards fields follow exact chat schemas above.

## 8. REPORTS AND EXPORTS

- Formats: PDF and Excel (`xlsx`).
- Generate: `POST /api/v1/projects/{project_id}/reports/pdf` and `/reports/excel`.
- List: `GET /api/v1/projects/{project_id}/reports`.
- Download: `GET /api/v1/reports/{report_id}/download`.
- Report statuses/job polling: **Not implemented**; generation is synchronous and `ProjectReportResponse` has no status field.

## 9. ADMIN AND DATA MANAGEMENT

- Users/roles, audit logs, source/dataset/rate/exchange-rate CRUD, pricing/CSV imports, company imports/verification, knowledge ingestion, quote-rate staging and refresh endpoints exist.
- Import templates: pricing: `salary_benchmarks`, `freelancer_rates`, `agency_rates`, `cloud_pricing`, `llm_api_pricing`, `exchange_rates`; company: `companies`, `company_services`, `company_portfolio`, `company_reviews`.
- Row validation, valid/invalid counts, dry-run, import batch listing and rollback exist for supported imports.
- Data freshness labels: `fresh` <=30 days, `aging` <=90 days, `stale` >90 days.
- ML status is `not_trained`, no models, deterministic estimate engine only.
- ML training/prediction UI/API behavior: **Not implemented**.

## 10. DESIGN TOKENS

Exact variables:

```css
:root {
  --background: 210 20% 98%;
  --foreground: 222 47% 11%;
  --card: 0 0% 100%;
  --card-foreground: 222 47% 11%;
  --primary: 222 47% 16%;
  --primary-foreground: 210 40% 98%;
  --secondary: 214 32% 91%;
  --secondary-foreground: 222 47% 11%;
  --muted: 210 40% 96%;
  --muted-foreground: 215 16% 47%;
  --accent: 215 25% 93%;
  --accent-foreground: 222 47% 11%;
  --destructive: 0 84% 60%;
  --destructive-foreground: 210 40% 98%;
  --border: 214 32% 91%;
  --input: 214 32% 91%;
  --ring: 222 47% 25%;
  --radius: 0.5rem;
}
```

Tailwind `darkMode: ["class"]`; semantic colors and `lg/md/sm` radii as shown in `tailwind.config.ts`. Custom fonts and custom spacing: **Not implemented**; Tailwind defaults apply.

Shared UI components: `AdminGovernanceTabs`, `Button`, `Card`, `CardContent`, `CardDescription`, `CardHeader`, `CardTitle`, `Input`, `Label`.

## 11. CURRENCIES, REGIONS AND FORMATTING

- Currencies: `INR`, `USD`, `GBP`, `EUR`, `AED`, `CAD`, `AUD`.
- Regions: `India`, `United States`, `United Kingdom`, `Europe`, `UAE`, `Canada`, `Australia`, `Global`. Aliases `US`/`USA` -> `United States`; `UK` -> `United Kingdom`.
- Rate types: `employee`, `freelancer`, `agency`, `consulting`, `enterprise`.
- Estimate detail/breakdown uses `Intl.NumberFormat` with `en-IN` for INR and `en-US` otherwise, currency style, maximum 0 fraction digits.
- Dashboard/chat mostly prepend currency code and use `Number(...).toLocaleString()`.
- Hours: plain numbers in UI; no shared formatter.
- Dates: `toLocaleString()` browser locale/time zone; no shared date formatter.

## 12. SAMPLE RESPONSES

The following 8 sample responses use fake placeholder values and real field names.

### 12.1 Dashboard

```json
{
  "is_empty": false,
  "projects_analyzed": 1,
  "estimates_count": 1,
  "quotations_count": 0,
  "includes_demo_data": true,
  "currency_totals": [
    {
      "currency": "INR",
      "estimate_count": 1,
      "total_expected_value": "1250000.00",
      "average_expected_cost": "1250000.00",
      "min_expected_cost": "1000000.00",
      "max_expected_cost": "1600000.00",
      "includes_demo_data": true
    }
  ],
  "cost_breakdown_by_category": [
    {
      "category": "Custom Software Development",
      "currency": "INR",
      "project_count": 1,
      "estimate_count": 1,
      "total_expected_cost": "1250000.00",
      "average_expected_cost": "1250000.00"
    }
  ],
  "regional_pricing_comparison": [
    {
      "region": "India",
      "city": "Bengaluru",
      "currency": "INR",
      "estimate_count": 1,
      "average_expected_cost": "1250000.00",
      "uses_demo_rates": true
    }
  ],
  "complexity_distribution": [
    {
      "complexity": "medium",
      "count": 1
    }
  ],
  "company_comparison_activity": {
    "total_companies_in_db": 3,
    "demo_companies_count": 3,
    "verified_companies_count": 0,
    "comparison_events_count": 0,
    "last_activity_at": null
  },
  "recent_estimates": [],
  "recent_quotations": []
}
```

### 12.2 Projects list

```json
[
  {
    "id": "00000000-0000-4000-8000-000000000001",
    "organization_id": "00000000-0000-4000-8000-000000000002",
    "created_by_user_id": "00000000-0000-4000-8000-000000000003",
    "name": "Example inventory portal",
    "description": "Fake project description",
    "category": "Custom Software Development",
    "target_country": "India",
    "target_city": "Bengaluru",
    "currency": "INR",
    "status": "estimated",
    "created_at": "2026-01-15T09:00:00Z",
    "updated_at": "2026-01-15T10:00:00Z"
  }
]
```

### 12.3 Scope

```json
{
  "project_id": "00000000-0000-4000-8000-000000000001",
  "modules": [
    {
      "id": "00000000-0000-4000-8000-000000000010",
      "name": "User management",
      "complexity": "medium",
      "sort_order": 1
    }
  ],
  "tasks": [
    {
      "id": "00000000-0000-4000-8000-000000000011",
      "title": "Implement authentication flow",
      "role_code": "backend_engineer",
      "complexity": "medium",
      "estimated_hours": "32.00",
      "risk_allowance_hours": "4.00",
      "infrastructure_requirement": "Standard",
      "dependencies": []
    }
  ],
  "hours_source": "deterministic_wbs_engine"
}
```

### 12.4 Estimate detail

```json
{
  "id": "00000000-0000-4000-8000-000000000101",
  "project_id": "00000000-0000-4000-8000-000000000001",
  "organization_id": "00000000-0000-4000-8000-000000000002",
  "requirement_id": null,
  "engine_version": "example-engine",
  "currency": "INR",
  "region": "India",
  "city": "Bengaluru",
  "rate_type": "agency",
  "confidence_level": "low",
  "data_coverage_pct": "70.00",
  "uses_demo_rates": true,
  "missing_rates_count": 0,
  "warnings": [
    "Example placeholder warning"
  ],
  "scenarios": {
    "minimum": {
      "scenario": "minimum",
      "hours_factor": 0.85,
      "total_hours": 100,
      "timeline_weeks": 8,
      "development_cost": 850000,
      "infrastructure_setup": 30000,
      "software_licenses": 10000,
      "third_party_services": 0,
      "qa_and_testing": 70000,
      "project_management": 40000,
      "deployment": 20000,
      "subtotal_before_contingency": 1020000,
      "contingency": 51000,
      "taxable_base": 1071000,
      "applicable_taxes": 192780,
      "total_project_cost": 1263780,
      "monthly_cloud": 12000,
      "monthly_apis": 3000,
      "monthly_subscriptions": 2000,
      "monthly_monitoring": 1000,
      "monthly_support": 5000,
      "recurring_monthly_cost": 23000,
      "annual_maintenance": 276000,
      "annual_cost": 276000,
      "assumptions": [
        "Example assumption"
      ],
      "wbs_tasks": []
    },
    "expected": {
      "scenario": "expected",
      "hours_factor": 1,
      "total_hours": 120,
      "timeline_weeks": 10,
      "development_cost": 1000000,
      "infrastructure_setup": 35000,
      "software_licenses": 12000,
      "third_party_services": 0,
      "qa_and_testing": 85000,
      "project_management": 50000,
      "deployment": 25000,
      "subtotal_before_contingency": 1207000,
      "contingency": 60350,
      "taxable_base": 1267350,
      "applicable_taxes": 228123,
      "total_project_cost": 1495473,
      "monthly_cloud": 14000,
      "monthly_apis": 3500,
      "monthly_subscriptions": 2500,
      "monthly_monitoring": 1200,
      "monthly_support": 6000,
      "recurring_monthly_cost": 27200,
      "annual_maintenance": 326400,
      "annual_cost": 326400,
      "assumptions": [
        "Example assumption"
      ],
      "wbs_tasks": []
    },
    "premium": {
      "scenario": "premium",
      "hours_factor": 1.25,
      "total_hours": 150,
      "timeline_weeks": 13,
      "development_cost": 1250000,
      "infrastructure_setup": 45000,
      "software_licenses": 15000,
      "third_party_services": 0,
      "qa_and_testing": 110000,
      "project_management": 65000,
      "deployment": 30000,
      "subtotal_before_contingency": 1515000,
      "contingency": 75750,
      "taxable_base": 1590750,
      "applicable_taxes": 286335,
      "total_project_cost": 1877085,
      "monthly_cloud": 18000,
      "monthly_apis": 4500,
      "monthly_subscriptions": 3200,
      "monthly_monitoring": 1500,
      "monthly_support": 8000,
      "recurring_monthly_cost": 35200,
      "annual_maintenance": 422400,
      "annual_cost": 422400,
      "assumptions": [
        "Example assumption"
      ],
      "wbs_tasks": []
    }
  },
  "config_snapshot": {},
  "component_sourcing": {
    "labour": "DEMO",
    "infra": "DEMO",
    "licenses": "DEMO",
    "monthly": "DEMO",
    "ratios": "assumption",
    "tax_gst": "assumption"
  },
  "is_partial": false,
  "estimate_status": "complete",
  "missing_roles": [],
  "rate_type_notice": null,
  "created_at": "2026-01-15T10:00:00Z"
}
```

### 12.5 Estimate breakdown

No separate breakdown endpoint is implemented. This route calls `GET /api/v1/estimates/{estimate_id}` and renders `scenarios.{minimum|expected|premium}.wbs_tasks`; use the estimate-detail response in 12.4.

### 12.6 Quotation analysis

```json
{
  "id": "00000000-0000-4000-8000-000000000201",
  "organization_id": "00000000-0000-4000-8000-000000000002",
  "project_id": "00000000-0000-4000-8000-000000000001",
  "document_id": null,
  "estimate_id": "00000000-0000-4000-8000-000000000101",
  "vendor_name": "Example Vendor Ltd.",
  "quoted_amount": "1600000.00",
  "currency": "INR",
  "scope_summary": "Example scope",
  "modules": [
    "User management"
  ],
  "timeline_weeks": "12.00",
  "timeline_text": "12 weeks",
  "team_composition": "Example team",
  "technology_stack": [
    "FastAPI",
    "Next.js"
  ],
  "infrastructure": "Example hosting",
  "maintenance_terms": "Not specified",
  "payment_terms": "Example terms",
  "exclusions": [],
  "warranty": "Not specified",
  "support_terms": "Not specified",
  "recurring_charges": null,
  "recurring_charges_note": "not found",
  "extraction_provider": "rules_only",
  "llm_consent_given": false,
  "status": "compared",
  "comparison_summary": {
    "estimate_id": "00000000-0000-4000-8000-000000000101",
    "estimate_currency": "INR",
    "minimum_estimate": 1263780,
    "expected_estimate": 1495473,
    "premium_estimate": 1877085,
    "quoted_amount_original": 1600000,
    "quoted_currency_original": "INR",
    "quoted_amount_normalized": 1600000,
    "variance_vs_expected_pct": 6.99,
    "fx_conversion": null,
    "findings_count": 1
  },
  "ocr_status": null,
  "line_items": [],
  "findings": [
    {
      "id": "00000000-0000-4000-8000-000000000202",
      "quotation_id": "00000000-0000-4000-8000-000000000201",
      "finding_type": "missing_testing",
      "severity": "medium",
      "confidence": "medium",
      "title": "No explicit mention of QA / testing",
      "explanation": "Example neutral evidence-backed finding",
      "evidence": {
        "matched": false
      },
      "suggested_question": "Is testing included?",
      "created_at": "2026-01-15T10:05:00Z"
    }
  ],
  "created_at": "2026-01-15T10:00:00Z",
  "updated_at": "2026-01-15T10:05:00Z"
}
```

### 12.7 Company profile

```json
{
  "id": "00000000-0000-4000-8000-000000000301",
  "name": "Example Technology Partner",
  "slug": "example-technology-partner",
  "official_website": "https://example.invalid",
  "country": "India",
  "city": "Bengaluru",
  "company_category": "software_development",
  "industry_focus": [
    "Retail"
  ],
  "technology_specialization": [
    "Python"
  ],
  "public_team_size": "20-50",
  "years_experience": 5,
  "delivery_model": "remote",
  "support_model": "business_hours",
  "public_pricing_min": null,
  "public_pricing_max": null,
  "public_pricing_currency": null,
  "verification_status": "estimated",
  "last_verified_at": null,
  "is_demo": true,
  "overall_score": 0.61,
  "data_coverage_pct": 0.5,
  "factor_contributions": [
    {
      "factor": "technology_fit",
      "weight": 0.3,
      "raw_score": 0.7,
      "contribution": 0.21,
      "status": "known",
      "explanation": "Example explanation"
    }
  ],
  "headquarters": "Bengaluru, India",
  "public_partnerships": [],
  "public_client_references": [],
  "public_pricing_note": null,
  "public_contact_email": null,
  "public_contact_phone": null,
  "source_urls": [
    "https://example.invalid/source"
  ],
  "field_provenance": {},
  "services": [],
  "portfolio": [],
  "reviews": [],
  "certifications": [],
  "updated_at": "2026-01-15T10:00:00Z"
}
```

### 12.8 Benchmarks

```json
[
  {
    "id": "00000000-0000-4000-8000-000000000401",
    "role_id": "00000000-0000-4000-8000-000000000402",
    "role_code": "backend_engineer",
    "role_name": "Backend Engineer",
    "source_id": "00000000-0000-4000-8000-000000000403",
    "source_name": "Example rate source",
    "source_url": "https://example.invalid/rates",
    "region": "India",
    "city": "Bengaluru",
    "rate_type": "agency",
    "currency": "INR",
    "unit": "hourly",
    "hourly_rate": "2500.00",
    "annual_salary": null,
    "collection_date": "2026-01-01",
    "effective_date": "2026-01-01",
    "expires_at": null,
    "verification_status": "estimated",
    "is_demo": true,
    "updated_at": "2026-01-15T10:00:00Z"
  }
]
```

## GAPS AND UNCERTAINTIES

- Estimate `scenarios` and `config_snapshot` are generic dicts in Pydantic; exact keys come from costing engine and scenario shape.
- Chat `sources`, `cards` and `tool_calls`, quotation `comparison_summary`, and import helper responses are generic dicts.
- Knowledge and CSV maximums not shared consistently: only quotation and 5 MiB pricing CSV limits are explicit.
- Frontend route protection is not centralized by Next.js middleware.
- Complete value sets for several free-form status/finding fields are not declared as enums.
- Infrastructure/server 500 responses are not fully predictable from source.
