# CostIntel AI — Production Deployment Guide

> **IMPORTANT:** Do NOT provision or activate any paid cloud hosting, managed database, or domain service without explicit user approval (**pehle mujhse poochho**). No hosting costs are estimated or invented here; check each provider's live pricing page before choosing infrastructure.

## 1. Prerequisites
- Docker Engine & Docker Compose v2
- TLS/HTTPS reverse proxy (`Caddyfile` included at repo root)
- Strong secrets in `.env` (never commit `.env`):
  - `ENVIRONMENT=production`
  - `JWT_SECRET_KEY` (32+ random characters; `backend/app/main.py` refuses startup if default or `< 32` chars)
  - `POSTGRES_PASSWORD` (strong random password)
  - `CORS_ORIGINS` (explicit HTTPS origin, e.g., `https://costintel.example.com`)
  - `NEXT_PUBLIC_API_URL` (same-site origin so `httpOnly` + `SameSite` cookies work seamlessly)
  - `LLM_PROVIDER=rules_only` (or `gemini` with `GEMINI_API_KEY` and `GEMINI_MODEL` set)

## 2. Production Stack (`docker-compose.prod.yml`)
```powershell
docker compose -f docker-compose.prod.yml up -d --build
docker compose -f docker-compose.prod.yml exec backend alembic current
```

## 3. HTTPS Reverse Proxy (`Caddyfile`)
Run Caddy pointing to `frontend:3000` and `backend:8000` on the same site (`{$DOMAIN_NAME}`) so `/api/*` and frontend share origin and `httpOnly` auth + CSRF cookies stay intact.

## 4. Backup & Restore (`scripts/backup.ps1`, `scripts/restore.ps1`)
- **Backup:** `.\scripts\backup.ps1` dumps PostgreSQL (`pg_dump -Fc`) and archives `backend/data/uploads/` (`private_uploads.zip`).
- **Restore:** `.\scripts\restore.ps1 -BackupFolder .\backups\<timestamp>` restores PostgreSQL and private uploads.

## 5. Security & Dependency Audits
- Run `pip-audit` (in Python 3.11+ container) and `npm audit --omit=dev` (in `frontend/`) before every release.
- See [docs/SECURITY.md](./SECURITY.md) for documented advisories (`postcss` transitive under `next@15.x`).
