# CostIntel AI — Production Readiness Checklist

> Last updated: 2026-12-17 (post-reconciliation)

- [ ] **Approval Gate:** Confirm explicit approval before provisioning any paid hosting, domain, or managed DB (**pehle mujhse poochho**).
- [ ] **Environment & Secrets:** `ENVIRONMENT=production`, `DEBUG=false`, `JWT_SECRET_KEY` (32+ chars), strong `POSTGRES_PASSWORD`, explicit `CORS_ORIGINS`.
- [ ] **HTTPS / Same-Site:** Reverse proxy (`Caddyfile`) terminating TLS and serving frontend + `/api/*` under the same site.
- [ ] **Database & Migrations:** `alembic upgrade head` -> `20261216_0011 (head)` verified on PostgreSQL.
- [ ] **Backups Tested:** Run `scripts/backup.ps1` and verify `scripts/restore.ps1` on a staging DB + `private_uploads.zip`.
- [x] **Dependency Audits (2026-12-17):** `pip-audit` clean on runtime deps; pip 25.0.1 has 12 build-time CVEs (fix: upgrade to 26.1.2+). `npm audit`: 2 vulns in transitive `postcss` via `next@15.5.29` (high), fix requires breaking `next@16.x` upgrade.
- [ ] **Rate Limiting:** Single Uvicorn worker (or configure Redis if scaling horizontally; in-memory limiter is per-process).
- [ ] **Data Disclosure:** Confirm `DEMO - UNVERIFIED` and `UNCALIBRATED HEURISTIC` warnings remain visible where non-sourced data is used.
- [x] **Official Collectors (2026-12-17):** ECB FX (`INR`, `USD`, `GBP`, `EUR`, `CAD`, `AUD`; `AED` missing) and Azure Retail Prices (`centralindia`, `southindia` VM/PostgreSQL/Storage/Bandwidth) staged via Phase 4 import (ECB batch: 6 rows, Azure batch: 76 rows). AWS: 21 staged (16 Hrs + 5 GB-Mo, 4 zero-price reservations flagged); NO DB import for AWS.
- [x] **Live Evals (2026-12-17):** `python -m evals.run --live-gemini` 34/34 pass, `case_pass_rate=1.0`, `citation_present_rate=1.0`, `grounded_retrieval_rate=1.0`, `unsupported_number_rate=0.0`, `upstream_unavailable=0`, `live_answered_cases=34`.
- [x] **Playwright (2026-12-17):** `smoke.spec.ts` 4.5s pass; `full_flow.spec.ts` 7.3s pass; 8/8 tests passing.
- [ ] **Docker Compose Health:** `docker compose up --build` -> backend `/healthz`, frontend `/`, DB `pg_isready` all green.