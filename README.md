# CostIntel AI — IT Project Cost Intelligence & Company Comparison Platform

Independent, deterministic, bottom-up IT & AI project cost estimation and vendor quotation comparison platform.

## Project Status

- **Phase 1 (Complete):** Monorepo architecture (`backend/`, `frontend/`), PostgreSQL + Docker Compose, FastAPI + SQLAlchemy + Alembic migrations (`organizations`, `users`, `projects`, `audit_logs`), bcrypt password hashing, JWT auth, RBAC, organization-level data isolation, Next.js + TypeScript + Tailwind + shadcn/ui auth & dashboard, and `pytest` tests.
- **Phase 2 (Complete):** Deterministic bottom-up cost estimation engine (`backend/app/costing/`), Alembic migration `20261215_0002` (`developer_roles`, `regional_rates`, `pricing_sources`, `estimation_config`, `project_requirements`, `project_modules`, `tasks`, `cost_estimates`, `cost_components`), salary-to-hourly converter, `DEMO - UNVERIFIED` seed rates with explicit warnings & low-confidence flag, `POST /api/v1/estimates`, `GET /api/v1/estimates/{id}`, `GET /api/v1/projects/{id}/estimates`, New Project Estimator & Recharts Cost Results UI, and unit/integration tests.
- **Phase 3 (Complete):** Requirement Analyzer & Scope Breakdown (`backend/app/llm/` provider abstraction with Gemini free tier, Ollama, and deterministic `rules_only` fallback; `20261215_0004` migration; `POST /projects/{id}/analyze`, `GET/PUT /projects/{id}/requirements`, `POST/GET /projects/{id}/scope`; Conversational Project Builder `/projects/builder` and editable Scope Breakdown `/projects/[id]/scope` wired to deterministic WBS & cost engine).
- **Phase 4 (Complete):** India-first & global pricing data management (`20261215_0003` migration: `exchange_rates`, `dataset_inventory`, `import_batches`, `cloud_pricing`, `llm_api_pricing`), CSV import pipeline with row-by-row Pydantic validation, currency-mixing rejection, original file preservation, dry-run & batch rollback, latest effective/non-expired rate resolution with explicit fallback warnings & verification-based confidence, Admin Data Manager (`/admin`) and Market Benchmark Explorer (`/benchmarks`).
- **Phase 5 (Complete):** Company Intelligence, Discovery & Comparison (`20261215_0005` migration: `companies`, `company_services`, `company_locations`, `company_portfolio`, `company_reviews`, `company_certifications`, `company_verification`), strictly 3 `DEMO COMPANY` seed rows (`is_demo=true`), provenance-tracked CSV import & rollback, explainable weighted scoring (missing data treated as `unknown` without penalty), Discovery (`/companies`), Profile (`/companies/[id]`), and 2–5 company Comparison (`/companies/compare`).
- **Phase 6 (Complete):** Quotation Upload, Extraction & Comparison (`20261215_0006` migration: `uploaded_documents`, `quotations`, `quotation_line_items`, `risk_findings`), magic-byte + zip-bomb + path-traversal validation, private org-isolated storage & authenticated download, local PDF/DOCX/XLSX/CSV extraction with explicit LLM consent gate, deterministic quote-vs-estimate comparison with neutral evidence-backed findings, and Quotation Upload/Analysis/Risk UI.
- **Phase 7 (Complete):** AI Project Cost Consultant Chatbot (`20261215_0007` migration: `conversations`, `chat_messages`), LangGraph `StateGraph` orchestrator (`backend/app/chatbot/`) with deterministic tools, prompt-injection sanitizer, number-guard blocking ungrounded figures, SSE streaming (`/api/v1/conversations/{id}/messages`), chat file attachment, per-user rate limiting, and responsive Chat Workspace (`/chat`).
- **Phase 8 (Complete):** RAG & Verified Source Retrieval (`20261215_0008` migration: `knowledge_documents`, `knowledge_chunks`, `retrieval_logs`), overlapping chunking, CPU `sentence-transformers` + FAISS index with automatic BM25/keyword fallback, SQL-level organization isolation, 2 `DEMO` seed documents, real `market_research` LangGraph node with citations, org-isolated Similar Projects (`/projects/{id}/similar`), Admin Knowledge Base (`/admin/knowledge`), and Data Source Explorer (`/data-sources`).
- **Phase 9 (Skipped):** ML training and prediction pipelines (deferred until validated historical project datasets exist).
- **Phase 10 (Complete):** Analytics Dashboard, PDF/Excel Reporting & Admin Governance (`20261215_0009` migration: `project_reports` + user preference columns), org-isolated currency-separated Dashboard (`/dashboard`), ReportLab PDF & OpenPyXL Excel exports (`/projects/[id]/reports`, audit-logged private downloads), Saved Projects (`/projects`), Chat History (`/chat/history`), User Settings (`/settings` with password change & estimation defaults), Admin Dashboard (`/admin` with Users/Roles, filterable Audit Logs, Data Freshness, Source Verification, and honest `not_trained` ML status), and enterprise Landing Page (`/`).
- **Phase 11 (Complete):** Security hardening, testing, performance & deployment (`backend/app/core/rate_limit.py` for login/register/upload/chat, HTTP security headers & tightened CORS in `backend/app/main.py`, production secret enforcement, `selectinload` N+1 fix in `report_service.py`, cross-org negative tests & E2E integration tests, coverage report, dependency audits, non-root `Dockerfile.prod` + `docker-compose.prod.yml`).

See [docs/PROJECT_SPEC.md](./docs/PROJECT_SPEC.md) and [docs/IMPLEMENTATION_PLAN.md](./docs/IMPLEMENTATION_PLAN.md) for full details.

### Product & Engineering Documents

- [Product requirements](./docs/prd.md)
- [Architecture](./docs/architecture.md)
- [Engineering and AI rules](./docs/Rules.md)
- [Phase plan and status](./docs/phases.md)
- [Design system](./docs/design.md)
- [Project memory and handoff](./docs/memory.md)

## Run without Docker (Local SQLite + Dev Servers)

If Docker Desktop is unavailable or disk space is limited, you can run CostIntel AI locally using `.venv` and SQLite (`backend/data/local.db` by default; set `DATABASE_URL` to use PostgreSQL):

```powershell
# Start backend (port 8000) and frontend (port 3000) with migrations + seed
.\run-local.ps1

# Stop both local servers
.\stop-local.ps1
```

Manual local startup:
```powershell
# Backend (uses backend/data/local.db if DATABASE_URL is not set)
cd backend
..\.venv\Scripts\alembic.exe upgrade head
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# Frontend (in another terminal)
cd frontend
$env:NEXT_PUBLIC_API_URL="http://localhost:8000"
npm run dev
```

## Quick Start (Docker Compose)

1. Copy environment variables:
   ```bash
   cp .env.example .env
   ```
2. Start PostgreSQL, FastAPI backend (runs `alembic upgrade head` on boot), and Next.js frontend:
   ```bash
   docker compose up --build
   ```
3. Access the services:
   - **Frontend:** http://localhost:3000
   - **Backend API Docs (Swagger):** http://localhost:8000/docs
   - **Health Check:** http://localhost:8000/api/v1/health

## Local Development & Tests

### Backend (`pytest`)
```bash
cd backend
..\.venv\Scripts\python.exe -m pytest -v
```

### Frontend (`npm run build`)
```bash
cd frontend
npm install
npm run build
```

## Production Deployment (Self-Hosted Docker Compose)

No paid cloud hosting is required—deploy on any Linux VM or local server with Docker:

1. Create `.env` from `.env.example` and set strong values for:
   - `POSTGRES_PASSWORD`
   - `JWT_SECRET_KEY` (at least 32 random characters; the API refuses to boot in `production` with the default key)
   - `CORS_ORIGINS` (your frontend origin, e.g. `https://costintel.yourdomain.com`)
   - `NEXT_PUBLIC_API_URL` (your backend API origin)
2. Build and start the hardened non-root production containers with healthchecks:
   ```bash
   docker compose -f docker-compose.prod.yml up -d --build
   ```
3. Verify container health:
   ```bash
   docker compose -f docker-compose.prod.yml ps
   curl http://localhost:8000/api/v1/health
   ```

## Security & Known Dependency Notes

- **Same-Site Cookie Deployment:** Authentication uses `httpOnly`, `SameSite=Lax`, `Secure` (in `production`) cookies paired with a double-submit `X-CSRF-Token` header on cookie-authenticated mutations. In production, deploy the frontend and backend under the same site (same registrable domain/scheme, e.g. `https://app.yourdomain.com` and `https://api.yourdomain.com` or reverse-proxied under `/api`) so `SameSite=Lax` cookies are sent reliably.
- **Rate Limiter Scope:** `SlidingWindowRateLimiter` (`backend/app/core/rate_limit.py`) is an in-memory sliding-window limiter per process. `backend/Dockerfile.prod` runs `--workers 1` so rate limits apply consistently across all requests without introducing an external Redis service. Scaling to multiple Uvicorn workers later would require a shared store (e.g., Redis).
- **Known Limitations & Advisories:**
  - **Image Quotation OCR:** `pytesseract` / `easyocr` are not bundled in the default image; image quotations gracefully report OCR unavailable and offer manual entry.
  - **`postcss <=8.5.22` (npm audit):** Nested inside `next` (`15.5.29`); remediating it requires a breaking major upgrade to `next@16.x`.
  - **`orjson 3.13.0` (pip-audit):** Transitive dependency with `PYSEC-2026-4403`–`4406` currently having no upstream patched release listed.
  - **`pillow>=13.0.0` & `filelock>=4.3.0`:** Require Python 3.11+ (`python:3.11-slim` in Docker installs the patched versions; local Python 3.10 `.venv` stays on `pillow 12.3.0` / `filelock 4.1.0`).


## Vendor Quotation Kit & Quote-to-Rates Pipeline
- **Standardized RFQ Kit**: [docs/VENDOR_QUOTATION_KIT.md](docs/VENDOR_QUOTATION_KIT.md) provides a 13-role standard brief (*AI Customer Support Automation Platform*), English + Hinglish vendor outreach templates, a quote response checklist, and explicit benchmarking consent text.
- **CSV Template**: `backend/data/templates/vendor_quote_rates.csv` (`agency_rates`-compatible schema with `quote_reference` and `consent_flag`).
- **Staging & 3-Vendor Aggregation Rule**:
  1. Consented vendor quotes (`consent_flag=true`) are staged into `vendor_quote_rate_staging` with SHA-256 `vendor_fingerprint` (raw vendor names are never exposed in benchmarks).
  2. Admins review and approve/reject staged rows in **Admin (`/admin`)** (`POST /api/v1/admin/vendor-quote-staging/review`).
  3. A `(role_code, region, city, rate_type, currency)` bucket is published to `regional_rates` (using median, min, max, and sample count) **only when >= 3 distinct vendors** are approved; `< 3` vendors returns `insufficient_data` and retains `DEMO` placeholders.
- **Automated Data Refresh**: `backend/scripts/refresh_market_data.py` (and Admin `/admin` refresh controls) updates ECB exchange rates and Azure/AWS cloud pricing.
