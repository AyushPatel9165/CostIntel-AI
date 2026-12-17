# CostIntel AI

**Independent, deterministic IT project cost intelligence and vendor quotation analysis**

CostIntel AI helps organizations estimate software, AI, cloud, data and cybersecurity project costs before selecting a supplier. It converts project requirements into a traceable work breakdown structure, calculates three cost scenarios, benchmarks regional rates, analyzes vendor quotations and generates audit-ready reports.

> Cost figures are calculated by the deterministic backend. The LLM layer may structure requirements or explain evidence, but it cannot invent rates, hours or project totals.

---

## Table of Contents

- [Overview](#overview)
- [Core Features](#core-features)
- [How It Works](#how-it-works)
- [Architecture](#architecture)
- [Technology Stack](#technology-stack)
- [Repository Structure](#repository-structure)
- [Frontend Routes](#frontend-routes)
- [Local Development](#local-development)
- [Docker Setup](#docker-setup)
- [Testing](#testing)
- [Security](#security)
- [Demo and Source Data](#demo-and-source-data)
- [Documentation](#documentation)
- [Current Limitations](#current-limitations)

---

## Overview

CostIntel AI provides an independent alternative to opaque supplier estimates:

- Buyers receive **Minimum, Expected and Premium** cost scenarios.
- Estimates are derived from project modules, roles, hours and documented regional rates.
- Vendor quotations are compared with the independent estimate, never used to create it.
- Missing, stale, demo or unverified data is displayed honestly instead of being treated as a verified value.
- Data, projects, chats, quotations and reports remain organization- and user-scoped.

### Who it is for

- Business owners and project sponsors
- Procurement and finance teams
- Product and engineering leaders
- Consultants and analysts
- Organization administrators
- Pricing and data administrators

---

## Core Features

### Project estimation

- Natural-language requirement analysis
- Gemini, Ollama or rules-only analysis providers
- Editable modules, tasks, roles, dependencies and effort
- Deterministic bottom-up cost engine
- Minimum, Expected and Premium scenarios
- Employee salary-to-hourly conversion
- Infrastructure, licenses, third-party, QA, PM, deployment and tax components
- Recurring monthly and annual operating costs
- Confidence, data coverage and missing-rate reporting

### Vendor quotation analysis

- PDF, DOCX, XLSX, CSV and image upload
- Magic-byte, archive and file-size validation
- Private organization-isolated document storage
- Local text extraction
- Optional LLM extraction with explicit consent
- Manual quotation entry and editing
- Currency normalization with timestamped exchange rates
- Evidence-based risk and scope-gap findings
- Duplicate line-item, recurring-charge, timeline and missing-documentation checks

### Company intelligence

- Company discovery and filtering
- 2–5 company comparison
- Explainable weighted scoring
- Missing data remains unknown rather than receiving a penalty
- Service, portfolio, review and certification records
- Provenance and verification states
- Demo company warnings

### Market and source data

- Regional role-rate explorer
- Pricing source explorer
- Exchange-rate data
- Dataset inventory
- LLM API pricing
- CSV import with validation, dry-run and rollback
- Vendor quote staging and 3-vendor publication threshold
- ECB exchange-rate refresh and Azure cloud-pricing refresh

### AI consultant

- Project-aware LangGraph conversations
- SSE streaming responses
- Deterministic tool use
- Prompt-injection and ungrounded-number guards
- Knowledge retrieval with citations
- FAISS semantic retrieval with keyword fallback
- Quotation attachment inside a linked project conversation

### Dashboard and exports

- Organization-level analytics
- Currency-separated cost totals
- Recent project, estimate and quotation activity
- Project reports in PDF and Excel
- Private, audit-logged report downloads
- Saved project and chat history views

### Administration

- Organization users and role management
- Filterable audit logs
- Data freshness and source verification summaries
- Pricing, company and knowledge data management
- Import batches and rollback
- Honest `not_trained` ML status

---

## How It Works

```text
1. Register or sign in
       |
       v
2. Create or describe a project
       |
       v
3. Analyze structured requirements
       |
       v
4. Review/edit modules and WBS tasks
       |
       v
5. Deterministic cost engine creates 3 scenarios
       |
       v
6. Review costs, assumptions, sources and confidence
       |
       v
7. Upload or manually add a vendor quotation
       |
       v
8. Compare quotation against the independent estimate
       |
       v
9. Review findings and export PDF/Excel reports
```

The cost engine owns project arithmetic. The LLM does not calculate or silently alter authoritative rates or totals.

---

## Architecture

```text
                  Browser
                    |
                    v
          Next.js 15 Frontend
       React 19 / TypeScript / Tailwind
                    |
          /api/v1 HTTP + cookies
                    |
                    v
          FastAPI Backend
        Pydantic / SQLAlchemy
                    |
       +------------+------------+
       |            |            |
       v            v            v
   Auth/RBAC   Domain Services  RAG
   Organizations Estimation     FAISS
   Audit         Quotations     Keyword fallback
   Reports       Company data
       |            |            |
       +------------+------------+
                    |
                    v
       PostgreSQL / SQLite database
                    |
       Private upload/report storage
```

### Request boundaries

- All tenant-sensitive backend queries are organization-scoped.
- Chat conversations are also scoped to the authenticated user.
- Company and public benchmark records are read-only global data sources.
- Uploaded quotation files and generated reports require authenticated private-storage authorization.
- Mutations use role guards and cookie-based CSRF protection.

---

## Technology Stack

### Frontend

| Technology | Purpose |
|---|---|
| Next.js 15 App Router | Application pages and routing |
| React 19 | UI components |
| TypeScript | Typed frontend contracts |
| Tailwind CSS 3 | Utility-first styling |
| Radix/shadcn-style primitives | Button, card, input and label components |
| Lucide React | Icons |
| Recharts | Cost and dashboard visualizations |
| Playwright | End-to-end testing |

### Backend

| Technology | Purpose |
|---|---|
| Python 3.11+ | Backend runtime |
| FastAPI | Versioned REST API |
| Pydantic 2 | Request and response validation |
| SQLAlchemy 2 | ORM and database access |
| Alembic | Database migrations |
| PostgreSQL | Docker production database |
| SQLite | Local development database |
| PyJWT / bcrypt | Authentication and password security |
| LangGraph | Consultant chat orchestration |
| Sentence Transformers / FAISS | Semantic knowledge retrieval |
| ReportLab / OpenPyXL | PDF and Excel reports |
| PyPDF / python-docx / openpyxl | Local quotation extraction |

---

## Repository Structure

```text
CostIntel-AI/
├── backend/
│   ├── app/
│   │   ├── api/v1/          # Versioned FastAPI routes
│   │   ├── chatbot/         # LangGraph workflow and tools
│   │   ├── costing/         # Deterministic WBS and cost engine
│   │   ├── core/            # Auth, database, settings and security
│   │   ├── llm/             # Gemini, Ollama and rules-only providers
│   │   ├── models/          # SQLAlchemy models
│   │   ├── schemas/         # Pydantic contracts
│   │   └── services/        # Domain and integration services
│   ├── alembic/             # Database migrations
│   ├── data/                # Local database, indexes and runtime data
│   ├── storage/             # Generated private reports
│   └── tests/               # Backend test suite
├── frontend/
│   ├── src/app/             # Next.js pages
│   ├── src/components/      # Shared UI components
│   ├── src/lib/api.ts       # Typed API client
│   └── src/types/           # Frontend data contracts
├── docs/                    # Product, architecture and design documents
├── docker-compose.yml
├── docker-compose.prod.yml
├── run-local.ps1
└── stop-local.ps1
```

---

## Frontend Routes

| Route | Purpose |
|---|---|
| `/` | Public landing page |
| `/login` | Sign in |
| `/register` | Create organization workspace |
| `/dashboard` | Organization dashboard |
| `/projects` | Saved projects and filters |
| `/projects/new` | Quick estimate creator |
| `/projects/builder` | Conversational scope builder |
| `/projects/[id]/scope` | Editable WBS and scope |
| `/estimates/[id]` | Estimate scenarios and warnings |
| `/estimates/[id]/breakdown` | Detailed task-level estimate |
| `/projects/[id]/quotations/upload` | Upload or manually create quotation |
| `/projects/[id]/quotations/[qid]` | Quotation edit and analysis |
| `/projects/[id]/risks` | Project risk findings |
| `/projects/[id]/reports` | PDF/Excel report management |
| `/companies` | Company discovery |
| `/companies/[id]` | Company profile |
| `/companies/compare` | Company comparison |
| `/benchmarks` | Regional rate and LLM pricing explorer |
| `/data-sources` | Pricing, dataset and knowledge source explorer |
| `/chat` | Consultant chat workspace |
| `/chat/history` | Conversation history |
| `/settings` | Profile and estimation preferences |
| `/admin` | Governance and data management |
| `/admin/knowledge` | Knowledge document ingestion |

The complete route and API contract is documented in [COSTINTEL_API_SUMMARY.md](./COSTINTEL_API_SUMMARY.md).

---

## Local Development

### Windows: recommended local script

Requirements:

- **Python 3.11** (required — matches CI and Dockerfiles; on Windows use `py -3.11 -m venv .venv`)
- Node.js 20+ and npm
- A project virtual environment at `.venv`

Create and activate the environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r backend\requirements.txt
```

Create a local environment file:

```powershell
Copy-Item .env.example .env
.\run-local.ps1
```

The local script:

- Uses SQLite if `DATABASE_URL` is unset
- Falls back to SQLite if a local PostgreSQL connection is unavailable
- Runs Alembic migrations
- Runs seed logic
- Starts FastAPI on port `8000`
- Starts Next.js on port `3000`

### Scheduled Market Data Refresh (Free / Local Cron or GitHub Action)

- **GitHub Actions:** `.github/workflows/refresh-data.yml` runs `backend/scripts/refresh_market_data.py` every Monday at `06:00 UTC` (and via manual `workflow_dispatch`) against an ephemeral local SQLite DB. **Note:** This workflow is strictly an endpoint/ingestion **health check** — it does **not** update or refresh your live local or production database.
- **Local Cron / Windows Task Scheduler:** Run `.\.venv\Scripts\python.exe backend\scripts\refresh_market_data.py` (with `PYTHONPATH=backend`) on your preferred schedule against your active `DATABASE_URL`.

Open:

- Frontend: http://localhost:3000
- API docs: http://localhost:8000/docs
- Health: http://localhost:8000/api/v1/health

Stop:

```powershell
.\stop-local.ps1
```

### Manual local startup

Backend:

```powershell
cd backend
..\.venv\Scripts\alembic.exe upgrade head
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Frontend:

```powershell
cd frontend
$env:NEXT_PUBLIC_API_URL="http://localhost:8000"
npm install
npm run dev
```

---

## Docker Setup

### Development stack

Create the environment file:

```powershell
Copy-Item .env.example .env
```

Start PostgreSQL, backend and frontend:

```powershell
docker compose up --build
```

Access:

- Frontend: http://localhost:3000
- Backend API docs: http://localhost:8000/docs
- Health: http://localhost:8000/api/v1/health

Stop:

```powershell
docker compose down
```

### Production stack

Set strong values in `.env`, including:

- `POSTGRES_PASSWORD`
- `JWT_SECRET_KEY` with at least 32 characters
- `CORS_ORIGINS`
- `NEXT_PUBLIC_API_URL`

Start:

```powershell
docker compose -f docker-compose.prod.yml up --build -d
```

Check:

```powershell
docker compose -f docker-compose.prod.yml ps
curl http://localhost:8000/api/v1/health
```

The production backend refuses to start with an insecure or short JWT secret.

---

## Testing

### Backend

```powershell
cd backend
..\.venv\Scripts\python.exe -m pytest -v
```

The suite includes authentication, RBAC, organization isolation, costing, quotation, company, pricing, collectors, chatbot, RAG, ML guards, and reports coverage.

### Chatbot Evaluation Harness (`backend/evals/`)

```powershell
cd backend
..\.venv\Scripts\python.exe -m evals.run
# Opt-in live Gemini evaluation (requires GEMINI_API_KEY and LLM_PROVIDER=gemini in .env):
..\.venv\Scripts\python.exe -m evals.run --live-gemini
```

### Official Data Collectors

Policy-checked collectors (`backend/app/collectors/`) enforce `robots.txt` checks, a 2-second minimum request gap, `CostIntelAICollector/1.0` User-Agent, and a strict host blocklist (no scraping of AmbitionBox, Naukri, Glassdoor, Indeed, LinkedIn, Clutch, Upwork, Fiverr, or GoodFirms). Admins can trigger dry-run or commit runs from `/admin` (`Official Data Collectors`).

### Frontend production build

```powershell
cd frontend
npm install
npm run build
```

### Playwright smoke tests

```powershell
cd frontend
npx playwright test
```

---

## Security

- JWT authentication
- HTTP-only auth cookies
- Double-submit CSRF token for cookie-authenticated mutations
- Password hashing
- Role-based route guards
- Organization-scoped database access
- Private upload and report storage
- File extension and magic-byte validation
- DOCX/XLSX zip-bomb and archive-entry limits
- Path-traversal protection
- Login, registration, upload and chat rate limiting
- Security response headers
- Audit logging for sensitive actions
- Production secret enforcement
- Non-root production backend container
- CORS allow-list configuration

When frontend and API are deployed on different registrable domains, configure cookies/CORS and the frontend API origin carefully. A reverse-proxy or same-site deployment is recommended.

---

## Data Status (Demo vs. Verified)

The application seeds explicit `DEMO` placeholders when real market data is missing and never mixes demo or unverified data silently with verified records.

| Dataset / Component | Status | Notes |
|---|---|---|
| `exchange_rates` (ECB) | **Sourced / Verified** | Timestamped FX conversion rates (`INR`, `USD`, `GBP`, `EUR`, `CAD`, `AUD`; `AED` missing) |
| `cloud_pricing` (AWS / Azure) | **Sourced / Verified** | Public compute, storage, and bandwidth baseline rows (Azure 76 staged, AWS 21 staged — NO DB import for AWS) |
| India `employee` rates (7 roles) | **Sourced (ODbL)** | Country-level `backend_dev`, `data_engineer`, `devops_engineer`, `frontend_dev`, `fullstack_dev`, `ml_engineer`, `solution_architect` from Stack Overflow Developer Survey |
| `tax_rate_india_gst` | **Verified** | Statutory 18% GST in `estimation_config` |
| `llm_api_pricing` | **Unverified** | `gemini-2.5-flash`, `gemini-2.5-pro`, `gpt-4o-mini`, `o3-mini` remain `unverified` pending direct official pricing page verification |
| India `employee` rates (6 missing roles) | **DEMO / Unavailable** | `ai_engineer`, `business_analyst`, `pm`, `qa_engineer`, `security_engineer`, `ui_ux_designer` (`N < 10` in survey) |
| India city-wise & `agency` / `freelancer` / `consulting` / `enterprise` rates | **DEMO - UNVERIFIED** | Remains `DEMO` until `>= 3` consented vendor quotes per `(role, city)` are approved |
| `estimation_config` effort/QA/PM/contingency/timeline ratios | **UNCALIBRATED HEURISTIC** | Documented heuristics prefixed with `UNCALIBRATED HEURISTIC:` until calibrated with delivery actuals |
| Seeded companies (3) & knowledge docs (2) | **DEMO** | Explicitly labeled `DEMO COMPANY` / `DEMO` |
| Phase 9 ML cost prediction | **Blocked (`< 500` real records)** | Guarded by `TrainingBlockedError`; falls back to deterministic engine |

The 3-vendor quote-to-rates pipeline publishes a regional rate bucket only after `>= 3` distinct consented, admin-approved vendor samples exist. See [docs/DATA_SOURCES.md](./docs/DATA_SOURCES.md), [docs/INDIA_PRICING_GAPS.md](./docs/INDIA_PRICING_GAPS.md), and [docs/VENDOR_QUOTATION_KIT.md](./docs/VENDOR_QUOTATION_KIT.md).

---

## Documentation

| Document | Purpose |
|---|---|
| [Project requirements](./docs/prd.md) | Product goals and user journeys |
| [Detailed specification](./docs/PROJECT_SPEC.md) | Domain and acceptance requirements |
| [Architecture](./docs/architecture.md) | System and request architecture |
| [Implementation plan](./docs/IMPLEMENTATION_PLAN.md) | Delivery phases |
| [Design system](./docs/design.md) | Product visual direction |
| [Engineering rules](./docs/Rules.md) | Implementation and AI guardrails |
| [API summary](./COSTINTEL_API_SUMMARY.md) | Frontend-rebuild API reference |
| [Data sources](./docs/DATA_SOURCES.md) | Source and provenance information |
| [Security](./docs/SECURITY.md) | Security model and deployment guidance |
| [Vendor quotation kit](./docs/VENDOR_QUOTATION_KIT.md) | Standardized quotation collection kit |

---

## Current Limitations

- Image OCR is unavailable unless OCR dependencies are installed; the backend reports `OCR unavailable` and supports manual entry.
- No refresh-token or silent session-refresh flow is implemented.
- ML training/prediction (`backend/app/ml/`) is guarded and blocked until `>= 500` real non-demo project records exist; chatbot falls back to the deterministic engine (`"ML model available nahi"`).
- Effort/QA/PM/contingency/timeline multipliers in `estimation_config` are labeled `UNCALIBRATED HEURISTIC` until calibrated with historical delivery actuals.
- Python 3.11+ is used in Docker for patched `dnspython`, `filelock`, and `pillow` wheels; running `pip-audit` on a local Python 3.10 `.venv` reports older versions for those packages.
- Next.js `postcss <=8.5.22` high advisory is transitive under `next@15.5.29` (fix requires breaking `next@16.x` upgrade; see [docs/SECURITY.md](./docs/SECURITY.md)).
- Report creation is synchronous; no background report-status endpoint exists.
- Knowledge ingestion is synchronous; no ingestion polling endpoint exists.
- The in-memory rate limiter is per process. Production currently uses one backend worker; Redis would be required for consistent limits across multiple workers.
- Dark mode is enabled in Tailwind configuration but the complete dark token set is not implemented.
- Next.js route-level middleware and shared authenticated layout are not implemented.
- The frontend does not expose every backend admin CRUD action yet.

---

## License

See [LICENSE](./LICENSE).