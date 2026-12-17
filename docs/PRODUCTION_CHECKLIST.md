# CostIntel AI — Production Readiness Checklist

- [ ] **Approval Gate:** Confirm explicit approval before provisioning any paid hosting, domain, or managed DB (**pehle mujhse poochho**).
- [ ] **Environment & Secrets:** `ENVIRONMENT=production`, `DEBUG=false`, `JWT_SECRET_KEY` (32+ chars), strong `POSTGRES_PASSWORD`, explicit `CORS_ORIGINS`.
- [ ] **HTTPS / Same-Site:** Reverse proxy (`Caddyfile`) terminating TLS and serving frontend + `/api/*` under the same site.
- [ ] **Database & Migrations:** `alembic upgrade head` -> `20261216_0011 (head)` verified on PostgreSQL.
- [ ] **Backups Tested:** Run `scripts/backup.ps1` and verify `scripts/restore.ps1` on a staging DB + `private_uploads.zip`.
- [ ] **Dependency Audits:** Run `pip-audit` inside the Python 3.11 container and `npm audit --omit=dev` in `frontend/`.
- [ ] **Rate Limiting:** Single Uvicorn worker (or configure Redis if scaling horizontally; in-memory limiter is per-process).
- [ ] **Data Disclosure:** Confirm `DEMO - UNVERIFIED` and `UNCALIBRATED HEURISTIC` warnings remain visible where non-sourced data is used.
