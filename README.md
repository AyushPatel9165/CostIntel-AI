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
- **Phases 8–11 (Pending):** RAG, ML pipelines, reporting/admin, and hardening.

See [docs/PROJECT_SPEC.md](./docs/PROJECT_SPEC.md) and [docs/IMPLEMENTATION_PLAN.md](./docs/IMPLEMENTATION_PLAN.md) for full details.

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
