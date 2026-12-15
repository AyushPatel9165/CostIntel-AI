# CostIntel AI — Implementation Plan

> **Source of Truth:** [docs/PROJECT_SPEC.md](./PROJECT_SPEC.md)  
> **Project Rules:** [.agent/rules/project.md](../.agent/rules/project.md)  
> **Core Principle:** Deterministic, explainable, bottom-up IT project cost estimation. Cost numbers must never be fabricated by an LLM.

---

## 1. Monorepo Folder Structure

```text
CostIntel AI/
├── .agent/
│   └── rules/
│       └── project.md
├── docs/
│   ├── PROJECT_SPEC.md
│   └── IMPLEMENTATION_PLAN.md
├── backend/
│   ├── alembic/
│   │   ├── versions/
│   │   ├── env.py
│   │   └── script.py.mako
│   ├── alembic.ini
│   ├── Dockerfile
│   ├── pyproject.toml / requirements.txt
│   ├── app/
│   │   ├── main.py
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   ├── database.py
│   │   │   ├── logging.py
│   │   │   └── security.py          # Password hashing (bcrypt/passlib), JWT, RBAC deps
│   │   ├── models/
│   │   │   ├── base.py
│   │   │   ├── organization.py
│   │   │   ├── user.py
│   │   │   ├── project.py
│   │   │   └── audit_log.py
│   │   ├── schemas/
│   │   │   ├── auth.py
│   │   │   ├── organization.py
│   │   │   ├── user.py
│   │   │   ├── project.py
│   │   │   └── audit_log.py
│   │   ├── api/
│   │   │   ├── deps.py              # Current user, RBAC role guards, org isolation
│   │   │   └── v1/
│   │   │       ├── router.py
│   │   │       ├── health.py
│   │   │       ├── auth.py
│   │   │       ├── organizations.py
│   │   │       ├── projects.py
│   │   │       └── audit_logs.py
│   │   ├── services/                # Deterministic engine, analyzers, RAG, ML (Phases 2-10)
│   │   └── utils/
│   └── tests/
│       ├── conftest.py
│       ├── test_auth.py
│       ├── test_rbac_isolation.py
│       └── test_projects.py
├── frontend/
│   ├── Dockerfile
│   ├── package.json
│   ├── next.config.ts
│   ├── tsconfig.json
│   ├── tailwind.config.ts
│   ├── components.json              # shadcn/ui configuration
│   └── src/
│       ├── app/
│       │   ├── layout.tsx
│       │   ├── globals.css
│       │   ├── page.tsx             # Landing Page
│       │   ├── login/page.tsx
│       │   ├── register/page.tsx
│       │   └── dashboard/page.tsx   # Main Dashboard (empty/onboarding state in Phase 1)
│       ├── components/
│       │   ├── ui/                  # shadcn/ui primitives
│       │   └── layout/              # AppShell, Sidebar, Header
│       ├── lib/
│       │   ├── api.ts               # Typed API client
│       │   ├── auth.ts              # Token/session helpers
│       │   └── utils.ts
│       └── types/
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
```

---

## 2. Database Schema (Normalized PostgreSQL)

All tables use UUID primary keys, `created_at` / `updated_at` UTC timestamps, foreign-key constraints, and indexes on tenant (`organization_id`) and lookup keys.

### Phase 1 Tables (Implemented in Phase 1)

1. **`organizations`**
   - `id` (UUID, PK)
   - `name` (VARCHAR(255), NOT NULL)
   - `slug` (VARCHAR(120), UNIQUE, NOT NULL, indexed)
   - `country` (VARCHAR(100), default `'India'`)
   - `city` (VARCHAR(100), nullable)
   - `is_active` (BOOLEAN, default `true`)
   - `created_at`, `updated_at` (TIMESTAMPTZ)

2. **`users`**
   - `id` (UUID, PK)
   - `organization_id` (UUID, FK -> `organizations.id` ON DELETE CASCADE, indexed, NOT NULL)
   - `email` (VARCHAR(255), UNIQUE, NOT NULL, indexed)
   - `full_name` (VARCHAR(255), NOT NULL)
   - `hashed_password` (VARCHAR(255), NOT NULL)
   - `role` (ENUM: `owner`, `admin`, `analyst`, `member`, `viewer`, NOT NULL, default `'member'`)
   - `is_active` (BOOLEAN, default `true`)
   - `created_at`, `updated_at` (TIMESTAMPTZ)

3. **`projects`**
   - `id` (UUID, PK)
   - `organization_id` (UUID, FK -> `organizations.id` ON DELETE CASCADE, indexed, NOT NULL)
   - `created_by_user_id` (UUID, FK -> `users.id` ON DELETE SET NULL, nullable)
   - `name` (VARCHAR(255), NOT NULL)
   - `description` (TEXT, nullable)
   - `category` (VARCHAR(120), NOT NULL, default `'Custom Software Development'`)
   - `target_country` (VARCHAR(100), NOT NULL, default `'India'`)
   - `target_city` (VARCHAR(100), nullable)
   - `currency` (VARCHAR(10), NOT NULL, default `'INR'`)
   - `status` (ENUM: `draft`, `scoped`, `estimated`, `archived`, default `'draft'`)
   - `created_at`, `updated_at` (TIMESTAMPTZ)
   - Index: `(organization_id, created_at)`

4. **`audit_logs`**
   - `id` (UUID, PK)
   - `organization_id` (UUID, FK -> `organizations.id` ON DELETE CASCADE, indexed, nullable for system events)
   - `user_id` (UUID, FK -> `users.id` ON DELETE SET NULL, indexed, nullable)
   - `action` (VARCHAR(120), NOT NULL, indexed) — e.g. `auth.register`, `auth.login`, `project.create`, `user.role_update`
   - `resource_type` (VARCHAR(100), NOT NULL)
   - `resource_id` (VARCHAR(100), nullable)
   - `details` (JSONB, nullable)
   - `ip_address` (VARCHAR(64), nullable)
   - `created_at` (TIMESTAMPTZ, NOT NULL, indexed)

### Subsequent Phase Tables (Phases 2–10)

| Phase | Tables | Key Relationships & Purpose |
| --- | --- | --- |
| **Phase 2** | `developer_roles`, `regional_rates`, `cost_estimates`, `cost_components` | Role catalog; country/city & engagement-model rates (employee/freelancer/agency/consulting/enterprise); 3 scenarios (`minimum`, `expected`, `premium`) linked to `projects`; itemized HR, infra, licenses, QA, PM, contingency, tax components. |
| **Phase 3** | `project_requirements`, `project_modules`, `tasks` | Structured functional/non-functional requirements per project; WBS modules and tasks with role, estimated hours, complexity, dependencies, and risk allowance. |
| **Phase 4** | `pricing_sources`, `dataset_inventory` | External benchmark provenance (source URL, license, region, currency, FX timestamp, collection date, quality status, verification status). |
| **Phase 5** | `companies`, `company_services`, `company_locations`, `company_portfolio`, `company_reviews`, `company_verification` | Public company profiles with strict separation of verified vs self-reported vs third-party vs estimated vs unavailable fields, source URLs, and retrieval dates. |
| **Phase 6** | `uploaded_documents`, `quotations`, `quotation_line_items`, `risk_findings` | Org-isolated document uploads (PDF/DOCX/XLSX/CSV/Image), extracted vendor quote items, deterministic variance & anomaly/risk findings. |
| **Phase 7** | `conversations`, `chat_messages` | Org- and user-scoped LangGraph AI Cost Consultant chat sessions, messages, tool call citations, attached project/estimate references. |
| **Phase 9** | `ml_model_versions` | MLflow/DVC-tracked Scikit-learn/XGBoost/LightGBM/CatBoost/PyTorch models, metrics (MAE, RMSE, R², MAPE), drift status. |

---

## 3. API Contracts

Base prefix: `/api/v1`

### Phase 1 Endpoints

| Method | Path | Auth / RBAC | Description |
| --- | --- | --- | --- |
| `GET` | `/api/v1/health` | Public | Service & DB connectivity healthcheck |
| `POST` | `/api/v1/auth/register` | Public | Create Organization + Owner User, return JWT access token & user/org profile |
| `POST` | `/api/v1/auth/login` | Public | Verify credentials, emit audit log, return JWT access token |
| `GET` | `/api/v1/auth/me` | Authenticated | Return current user + organization info |
| `GET` | `/api/v1/organizations/current` | Authenticated | Get current user's organization |
| `GET` | `/api/v1/organizations/users` | `owner`, `admin` | List users in current organization (org-isolated) |
| `PATCH` | `/api/v1/organizations/users/{user_id}/role` | `owner`, `admin` | Update member role within same organization |
| `GET` | `/api/v1/projects` | Authenticated | List projects belonging to current organization |
| `POST` | `/api/v1/projects` | `owner`, `admin`, `analyst`, `member` | Create a project in current organization |
| `GET` | `/api/v1/projects/{project_id}` | Authenticated | Fetch single project (404/403 if outside org) |
| `GET` | `/api/v1/audit-logs` | `owner`, `admin` | View organization-scoped audit logs |

### Planned Endpoints (Phases 2–10)

- **Phase 2:** `POST /api/v1/estimates/calculate`, `GET /api/v1/projects/{id}/estimates`, `GET /api/v1/rates/roles`, `GET /api/v1/rates/regional`
- **Phase 3:** `POST /api/v1/projects/{id}/analyze-requirements`, `GET/PUT /api/v1/projects/{id}/wbs`
- **Phase 4:** `GET/POST /api/v1/pricing-sources`, `POST /api/v1/datasets/import`, `GET /api/v1/benchmarks`
- **Phase 5:** `GET/POST /api/v1/companies`, `GET /api/v1/companies/{id}`, `POST /api/v1/companies/compare`
- **Phase 6:** `POST /api/v1/projects/{id}/quotations/upload`, `GET /api/v1/quotations/{id}/analysis`
- **Phase 7:** `POST /api/v1/conversations`, `GET /api/v1/conversations/{id}/messages`, `POST /api/v1/conversations/{id}/stream`
- **Phase 8:** `POST /api/v1/rag/search`, `GET /api/v1/rag/citations`
- **Phase 9:** `POST /api/v1/ml/predict`, `GET /api/v1/ml/models`
- **Phase 10:** `GET /api/v1/dashboard/summary`, `POST /api/v1/projects/{id}/reports/pdf`, `POST /api/v1/projects/{id}/reports/excel`, `GET/PATCH /api/v1/admin/*`

---

## 4. Screen List (22 Required Screens)

| # | Screen | Route | Phase |
| --- | --- | --- | --- |
| 1 | Landing Page | `/` | Phase 1 (shell) / Phase 10 (polish) |
| 2 | Authentication (Login & Register) | `/login`, `/register` | Phase 1 |
| 3 | Main Dashboard | `/dashboard` | Phase 1 (empty state) / Phase 10 (full) |
| 4 | New Project Estimator | `/projects/new` | Phase 2–3 |
| 5 | Conversational Project Builder | `/projects/builder` | Phase 7 |
| 6 | AI Cost Consultant Chatbot | `/chat` | Phase 7 |
| 7 | Project Scope Breakdown | `/projects/[id]/scope` | Phase 3 |
| 8 | Cost Estimation Results | `/projects/[id]/estimate` | Phase 2 |
| 9 | Detailed Cost Breakdown | `/projects/[id]/estimate/breakdown` | Phase 2 |
| 10 | Company Discovery | `/companies` | Phase 5 |
| 11 | Company Profile | `/companies/[id]` | Phase 5 |
| 12 | Company Comparison | `/companies/compare` | Phase 5 |
| 13 | Quotation Upload | `/projects/[id]/quotations/upload` | Phase 6 |
| 14 | Quotation Analysis | `/projects/[id]/quotations/[qid]` | Phase 6 |
| 15 | Risk Analysis | `/projects/[id]/risks` | Phase 6 |
| 16 | Project Reports | `/projects/[id]/reports` | Phase 10 |
| 17 | Saved Projects | `/projects` | Phase 1–3 |
| 18 | Chat History | `/chat/history` | Phase 7 |
| 19 | Market Benchmark Explorer | `/benchmarks` | Phase 4 |
| 20 | Data Source Explorer | `/data-sources` | Phase 4 |
| 21 | User Settings | `/settings` | Phase 10 |
| 22 | Admin Dashboard | `/admin` | Phase 10 |

---

## 5. Phase-Wise Breakdown (11 Phases)

- **Phase 1: Project Architecture, Database & Authentication**
  - Monorepo (`backend/`, `frontend/`), `docker-compose.yml` (PostgreSQL + backend + frontend), `.env.example`, `README.md`.
  - FastAPI + SQLAlchemy + Alembic migrations for `organizations`, `users`, `projects`, `audit_logs`.
  - Secure password hashing, JWT auth, RBAC, organization-level isolation, audit logging.
  - Next.js + TypeScript + Tailwind + shadcn/ui login, register, and empty-state dashboard.
  - `pytest` auth/RBAC/isolation tests.

- **Phase 2: Independent Deterministic Cost Estimation Engine**
  - `developer_roles`, `regional_rates`, `cost_estimates`, `cost_components` models & migrations.
  - Deterministic calculation formula (`Hours × Regional Rate` + infra, licenses, QA, PM, deployment, contingency, taxes).
  - Three scenarios (`minimum`, `expected`, `premium`) with explicit assumptions and confidence/data-coverage metadata.
  - Unit tests verifying formulas and zero LLM involvement in pricing math.

- **Phase 3: Project Requirement Analyzer & Scope Breakdown**
  - `project_requirements`, `project_modules`, `tasks` models.
  - Requirement structuring + WBS generator for Software, AI/Automation, Data, Cloud, Security categories.
  - Scope breakdown & estimator UI screens.

- **Phase 4: India-First & Global Pricing Data Management**
  - India city-level rates (Bengaluru, Mumbai, Delhi NCR, Hyderabad, Pune, Chennai, Indore, Ahmedabad, Jaipur, Kolkata, Other) and global markets (US, UK, Europe, UAE, Canada, Australia, Global).
  - Separate employee salary-to-productive-hourly conversion vs freelancer/agency/consulting/enterprise rates.
  - `pricing_sources`, `dataset_inventory`, Benchmark & Data Source Explorer UI.

- **Phase 5: Company Intelligence & Discovery**
  - Normalized company schema with strict provenance (`verified`, `self_reported`, `third_party`, `estimated`, `unavailable`) + source URLs and retrieval dates.
  - Search, filtering, weighted explainable comparison scoring, Discovery/Profile/Comparison screens.

- **Phase 6: Quotation Upload & Comparison**
  - Secure file upload (PDF, DOCX, XLSX, CSV, images) with type/size validation and org isolation.
  - Quote extraction and deterministic comparison against independent estimate; Risk Findings & anomaly flags.

- **Phase 7: AI Chatbot with LangGraph & Tool Calling**
  - Configurable LLM provider abstraction (local Ollama supported by default, no paid APIs without approval).
  - LangGraph multi-node workflow calling the deterministic cost engine, company DB, and quote analyzer.
  - Streaming conversational workspace UI.

- **Phase 8: RAG & Verified Source Retrieval**
  - Sentence Transformers + FAISS indexing over verified pricing sources, datasets, and technical docs with inline citations.

- **Phase 9: ML Training & Prediction Pipelines**
  - Scikit-learn, XGBoost, LightGBM, CatBoost, Isolation Forest, K-Means/DBSCAN, SHAP, MLflow/DVC/Evidently — activated only when validated historical datasets exist, kept separate from deterministic baseline.

- **Phase 10: Dashboard, Reporting & Admin Interface**
  - Real backend analytics dashboard, PDF & Excel report generation, User Settings, and Admin Data Management interface.

- **Phase 11: Security, Testing, Performance & Deployment**
  - Rate limiting, security hardening, end-to-end integration tests, performance tuning, production deployment configs.
