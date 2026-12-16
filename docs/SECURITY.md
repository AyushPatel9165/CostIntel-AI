# CostIntel AI — Security Posture & Accepted Dependency Risks

## Implemented Security Controls
- **Authentication**: Password hashing via `passlib[bcrypt]`; JWT signing/verification via `PyJWT` (`HS256`, `python-jose` & `ecdsa` removed).
- **Cookie & CSRF Protection**: `httpOnly`, `SameSite=lax` (and `Secure` in production) auth cookies with `X-CSRF-Token` validation for cookie-authenticated state-changing requests, plus Bearer token fallback.
- **RBAC & Organization Isolation**: Every tenant-scoped resource (`projects`, `estimates`, `quotations`, `uploaded_documents`, `reports`, `conversations`, `org_private` knowledge documents) enforces `organization_id` isolation and role checks.
- **Upload Security**: Extension whitelist, magic-byte inspection, 10 MB size cap, randomized UUID filenames in private storage (never publicly served), and path-traversal rejection.
- **AI / Cost Safety**: Deterministic costing engine has zero LLM/random imports; chatbot enforces a numeric output guard against grounded tool outputs and sanitizes untrusted document/quotation text against prompt injection.
- **Container Hardening**: `backend/Dockerfile` and `backend/Dockerfile.prod` use `python:3.11-slim`, upgrade `pip>=26.2.0` and `setuptools>=84.1.0`, and `Dockerfile.prod` runs as non-root `appuser`.

---

## Accepted Dependency Risks (No Actionable Non-Breaking Fix Upstream)

### 1. `orjson == 3.13.0` (`PYSEC-2026-4403`, `PYSEC-2026-4404`, `PYSEC-2026-4405`, `PYSEC-2026-4406`)
- **Container Status (Resolved in Docker)**: In the rebuilt `python:3.11-slim` Docker container (`langgraph-sdk 0.4.17` / `langsmith 0.16.12`), `orjson` is no longer installed (`meteorjson` is used instead), and `pip-audit` inside the container reports **`No known vulnerabilities found`**.
- **Local Python 3.10 `.venv` Status**: Still present in local `.venv` as a transitive dependency of older `langgraph-sdk` / `langsmith` (`fix_versions = []`), **not imported anywhere** in `backend/app/` or `backend/tests/`, and never parses untrusted HTTP input.
- **Risk Assessment**: **Low / Not Exploitable**.

### 2. `postcss <= 8.5.22` via `next@15.5.29` (`GHSA-qx2v-qp2m-jg93`, `GHSA-6g55-p6wh-862q`, `GHSA-fxqj-rqcc-2cmp`, `GHSA-r28c-9q8g-f849`)
- **Upstream Fix Status**: Bundled inside `next@15.5.29`; `npm audit fix --force` requires a breaking major upgrade to `next@16.5.1`.
- **Usage in CostIntel AI**: `postcss` is used **only at build time** (`next build`) to compile static application CSS (`globals.css` / Tailwind CSS).
- **Risk Assessment**: **Low / Not Exploitable at Runtime**. No untrusted or user-supplied CSS or `sourceMappingURL` input is ever passed to `postcss` in production.
- **Review Trigger**: Upgrade to `next@16.x` during a planned major frontend framework upgrade.

---

## Data Licensing & ODbL v1.0 Share-Alike Note
- **Stack Overflow Developer Survey 2026** (`backend/data/real_sources/so_2026_india_employee_salaries.csv`) is licensed under the **Open Database License (ODbL v1.0)** with attribution to **Stack Overflow**.
- Under ODbL v1.0 Share-Alike terms, any publicly distributed derivative database or adapted benchmark table built from the Stack Overflow survey dataset must also be offered under ODbL v1.0 with attribution preserved.
