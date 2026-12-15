# CostIntel AI — Architecture

**Last reviewed:** 2026-12-15  
**Product requirements:** [prd.md](./prd.md)  
**Engineering constraints:** [Rules.md](./Rules.md)

## 1. System overview

CostIntel AI is a browser-based, organization-aware application. A Next.js frontend calls a versioned FastAPI backend. Domain services validate and persist project, pricing, company, quotation, knowledge, and reporting data. LLMs assist with structured language tasks, while cost calculations remain in the deterministic costing domain.

```mermaid
flowchart LR
    U[User / Admin] --> FE[Next.js + React + TypeScript]
    FE -->|Typed API calls, Bearer auth| API[FastAPI /api/v1]
    API --> AUTH[Auth, RBAC, org isolation]
    API --> SVC[Domain services]
    SVC --> COST[Deterministic costing + WBS]
    SVC --> LLM[LLM provider abstraction]
    SVC --> RAG[Verified-source retrieval]
    SVC --> DB[(SQLAlchemy database)]
    SVC --> FILES[Private document storage]
    DB --> MIG[Alembic migrations]
    LLM --> GEM[Gemini, when configured/approved]
    LLM --> OLL[Local Ollama]
    LLM --> RULES[Rules-only fallback]
    RAG --> IDX[Local vector / keyword index]
```

## 2. Main request flows

### Project-to-estimate

1. The frontend submits an authenticated request through `frontend/src/lib/api.ts`.
2. FastAPI validates the request schema and resolves the user and organization.
3. The requirement service structures scope and records unknowns or follow-up questions.
4. The user reviews the scope and work breakdown structure.
5. The cost-estimation service combines task effort, regional rates, and supported cost components.
6. The estimate and its assumptions are persisted and returned to the frontend.

### Quotation analysis

1. The API checks authentication, project access, file type/content, and size constraints.
2. The upload is stored in private backend storage; metadata is stored in the database.
3. Extraction is local by default. Any external processing must follow the configured consent and approval policy.
4. Comparison uses the independent estimate and extracted quotation data.
5. Findings are phrased as evidence-backed risks or gaps, not allegations.

### Chat and retrieval

1. The LangGraph workflow receives the conversation and authorized project context.
2. Untrusted instructions and document text are isolated; deterministic tools provide any numerical outputs.
3. Retrieval can use indexed knowledge with keyword/BM25 fallback.
4. The response is checked against tool outputs for unsupported numbers and cites sources where available.

## 3. Component responsibilities

| Component | Responsibility |
| --- | --- |
| `frontend/src/app/` | Next.js routes and page-level UI for projects, estimates, companies, quotations, chat, admin, and reporting. |
| `frontend/src/lib/` and `frontend/src/types/` | API client/utilities and shared frontend data contracts. |
| `backend/app/api/v1/` | HTTP routing, request/response boundaries, and dependency wiring under `/api/v1`. |
| `backend/app/core/` | Settings, database sessions, authentication/security, logging, and cross-cutting controls. |
| `backend/app/services/` | Requirement, costing, company, quotation, retrieval, reporting, and audit use cases. |
| `backend/app/costing/` | Deterministic work breakdown, rate conversion, and cost calculations. |
| `backend/app/llm/` | Provider abstraction and structured requirement-analysis providers. |
| `backend/app/chatbot/` | LangGraph workflow, guarded tools, and untrusted-text/numeric-output safeguards. |
| `backend/app/models/` and `backend/app/schemas/` | SQLAlchemy persistence models and Pydantic contracts. |
| `backend/alembic/` | Versioned database schema migrations. |
| `backend/tests/` | Backend unit, integration, domain, and security-isolation tests. |
| `backend/storage/` | Private runtime document storage; do not treat uploaded contents as source code. |
| `docs/` | Product, architecture, policy, design, phase, and handoff documentation. |

## 4. Technology and persistence

- **Frontend:** Next.js 15, React 19, TypeScript, Tailwind CSS, Radix/shadcn-style UI primitives, Lucide icons, and Recharts.
- **Backend:** Python, FastAPI, Pydantic, SQLAlchemy, Alembic, and Uvicorn.
- **Database:** PostgreSQL in Docker Compose; local development can use SQLite through configuration.
- **Authentication:** JWT bearer tokens, bcrypt password hashing, role checks, and organization-scoped access.
- **AI orchestration:** LangGraph chatbot; provider abstraction supports Gemini, Ollama, and deterministic rules-only behavior.
- **Retrieval:** Sentence Transformers/FAISS when available, with a keyword/BM25 fallback.
- **Documents and reports:** Local extraction libraries for supported document formats and PDF/Excel report generation.
- **Runtime:** Dockerfiles and Docker Compose; local dev commands are documented in [README.md](../README.md).

Do not introduce a second framework or persistence mechanism for an existing responsibility without an explicit design decision.

## 5. Data and tenant boundaries

- Every protected request must resolve the authenticated user and organization before accessing tenant data.
- Services and queries must scope projects, conversations, quotations, reports, and company/admin operations to the correct organization and role.
- Uploaded files are private runtime data; authorization must be rechecked for reads and downloads.
- Pricing and company data must retain provenance, region, currency, freshness, and verification state where applicable.
- Migrations are the source of truth for relational schema changes; do not make manual production schema edits.

## 6. Configuration and external services

Settings are environment-driven. Local secrets belong in an ignored `.env` file and must never be embedded in frontend bundles, source code, logs, or documentation. `.env.example` is a placeholder-only template.

External LLM use is optional and must not be a prerequisite for core estimation. The rules-only provider is the deterministic fallback. Any paid API, paid cloud resource, subscription, or transmission of private customer data requires explicit approval.

## 7. Operational boundaries

- The frontend must never calculate authoritative project costs.
- The LLM layer may structure or explain; it may not invent rates, hours, budgets, or supported numerical claims.
- The cost service owns cost arithmetic and returns traceable component data.
- The database is the system of record for persisted application data; indexes are rebuildable retrieval aids.
- Production behavior must not depend on demo seed data or development defaults.
