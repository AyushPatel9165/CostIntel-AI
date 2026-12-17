# CostIntel AI — Delivery Phases

**Status source:** [README.md](../README.md), reviewed 2026-12-17
**Detailed baseline plan:** [IMPLEMENTATION_PLAN.md](./IMPLEMENTATION_PLAN.md)

## Status key

- **Complete:** Reported complete in the current project README; re-run relevant tests before relying on that status.
- **Deferred:** Intentionally postponed until its data or product prerequisites exist.

## Phase plan

| Phase | Scope | Status |
| --- | --- | --- |
| 1. Foundation and authentication | Monorepo, API, database/migrations, organizations, users, projects, JWT auth, RBAC, audit, initial frontend. | Complete |
| 2. Deterministic cost engine | Role/rate data, work breakdown, cost components, three estimate scenarios, assumptions and confidence. | Complete |
| 3. Requirements and scope | Structured requirement analysis, clarifying questions, editable modules/tasks, WBS and project builder. | Complete |
| 4. Pricing data management | Regional/global pricing, exchange-rate-aware data, validation/imports, benchmarks and source administration. | Complete |
| 5. Company intelligence | Company records, provenance, discovery, profile, comparison and explainable scoring. | Complete |
| 6. Quotations | Private uploads, safe extraction, independent estimate comparison, risk findings and quotation UI. | Complete |
| 7. Cost consultant chatbot | LangGraph workflow, deterministic tools, guarded numerical claims, streaming, conversation history and attachments. | Complete |
| 8. Verified-source retrieval | Organization-aware knowledge records, local indexing/fallback retrieval, citations, related-project search and admin management. | Complete |
| 9. ML training and prediction | Validated historical data, reproducible training/evaluation, model governance, explainability and drift monitoring. | Deferred |
| 10. Dashboard, reports and governance | Organization-scoped analytics, PDF/Excel reporting, user settings, admin, audit and data-governance screens. | Complete |
| 11. Security, testing and deployment | Rate limiting, security headers, production configuration, integration/security tests, performance and deployment hardening. | Complete |

## Phase gates

Before starting a phase:

1. Confirm prerequisites and the current Git/worktree state.
2. Define the phase's user-visible scope, schema/API changes, and acceptance checks.
3. Review relevant existing code and reuse existing patterns.
4. Identify security, privacy, data-source, and cost implications.

Before marking a phase complete:

1. Run the focused tests and builds for the changed behavior.
2. Verify the acceptance criteria against the running implementation, not just the presence of files.
3. Confirm migrations and rollback expectations where schema changed.
4. Update the README and relevant product/architecture/design documentation.
5. Record completed items, limitations, and follow-up work in [memory.md](./memory.md).

## Phase 9 entry criteria

Phase 9 remains deferred until the project has enough authorized, representative, labeled historical data to train and evaluate a model responsibly. Before activation:

- Document data ownership, consent, provenance, units, and quality.
- Define a leakage-resistant train/validation/test strategy and suitable baselines.
- Report MAE/RMSE and other task-appropriate metrics against a deterministic baseline.
- Keep predictions separate from the deterministic estimate and show uncertainty/limitations.
- Do not market a model as trained or reliable until evaluation supports that claim.

## Current focus

The current documentation task adds a product brief, architecture, engineering rules, design system, phase map, and handoff memory. Existing non-documentation worktree changes predate this task; review them independently and do not assume they are part of this documentation delivery.

## Verified Evidence Summary (2026-12-17)

| Area | Verified Evidence |
| --- | --- |
| **Backend tests** | `pytest`: 112 passed |
| **Frontend build** | `npx tsc --noEmit` pass, `npm run lint` pass, `npm run build`: 19/19 static pages |
| **Playwright E2E** | 8 passed (smoke 4.5s, full_flow 7.3s, 6 workflow tests) |
| **Mock eval** | 34/34 passed, `case_pass_rate=1.0`, `citation_present_rate=1.0`, `grounded_retrieval_rate=1.0`, `unsupported_number_rate=0.0` |
| **Live Gemini eval** | 34/34 passed, `case_pass_rate=1.0`, `citation_present_rate=1.0`, `grounded_retrieval_rate=1.0`, `unsupported_number_rate=0.0`, `live_answered_cases=34` |
| **Phase 2 timeline** | 3 same-role tasks × 110.88h = 332.64h / 35h/week = **9.50 weeks** (test asserts `timeline_weeks == Decimal("9.50")`); `3.96 weeks` is explicitly WRONG (incorrect parallel assumption) |
| **Minimal SaaS run** | 4 tasks × backend_dev = **4.46 weeks** |
| **Phase 4 data** | ECB: 6 staged (AED missing); Azure: 76 staged (38 centralindia + 38 southindia); AWS: 21 staged (16 Hrs + 5 GB-Mo, 4 zero-price reservations flagged); NO DB import for AWS |
| **India roles** | 7/13 sourced (backend_dev, data_engineer, devops_engineer, frontend_dev, fullstack_dev, ml_engineer, solution_architect); 6 missing/unverified (ai_engineer, business_analyst, pm, qa_engineer, security_engineer, ui_ux_designer) |
| **City/agency/LLM pricing** | DEMO/UNVERIFIED (requires ≥3 consented vendor quotes per bucket) |
| **Phase 9** | Deferred until ≥500 consented/validated real records |
| **Phase 11** | pip: 12 CVEs (build tool only); npm: 2 vulns in postcss via Next.js 15 (Next 16 deferred); HTTPS/backup-restore/ops partial |