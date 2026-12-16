# CostIntel AI — Launch Readiness Checklist

**Status:** Pre-launch planning document. **No paid services have been activated.**  
**Pricing Retrieval Date:** 2026-12-16

---

## 1. Local Demo vs. Public Launch

| Dimension | Local Demo (`run-local.ps1` / `docker-compose.yml`) | Public Production Launch (`docker-compose.prod.yml` / Cloud) |
| --- | --- | --- |
| **Database** | SQLite (`backend/data/local.db`) or local Docker Postgres | Managed PostgreSQL with automated backups & PITR |
| **Transport & Auth Cookies** | `http://localhost:3000` (same-site HTTP) | Mandatory **HTTPS** (`Secure`, `httpOnly`, `SameSite=Lax` cookies) behind TLS reverse proxy |
| **Secrets** | `.env` local dev defaults (`ENVIRONMENT=development`) | Strong 32+ char `JWT_SECRET_KEY`, unique `POSTGRES_PASSWORD` (API refuses to boot in `production` with default secret) |
| **Rate Limiting** | In-memory `SlidingWindowRateLimiter` (single worker) | Shared store (e.g., Redis) if scaling >1 Uvicorn worker, plus edge/WAF rate limiting |
| **LLM Provider** | `rules_only` default or local Ollama / free-tier Gemini | Explicit user consent + strict quota/budget controls (never depend on one paid key without approval) |
| **DEMO Data** | Seeded `DEMO - UNVERIFIED` rates & `DEMO COMPANY` rows | Replace DEMO rates with verified/consented benchmarks, or keep prominent **DEMO** disclosure banners |

---

## 2. Public Launch Technical & Legal Checklist

- [ ] **HTTPS / TLS:** Terminate TLS 1.2/1.3 at reverse proxy (Caddy/Nginx/Cloudflare/PaaS ingress) and enforce HTTPS redirects + HSTS. Note: frontend and backend must share the same site/domain (`app.example.com` + `api.example.com`) so `httpOnly` + `SameSite` cookies work reliably.
- [ ] **Automated Database Backups:** Enable daily automated PostgreSQL snapshots + Point-in-Time Recovery (PITR) and test restore into a staging DB before launch.
- [ ] **Secrets Management:** Store `JWT_SECRET_KEY`, `POSTGRES_PASSWORD`, and optional `GEMINI_API_KEY` in platform secret manager (never in Git or frontend env vars). Verify `ENVIRONMENT=production` and `DEBUG=false`.
- [ ] **Rate Limiting & Abuse Protection:** Keep `SlidingWindowRateLimiter` active on `/auth/login`, `/auth/register`, `/upload`, `/chat`; if running multiple backend workers, add a shared Redis rate-limit store or edge rate limiting.
- [ ] **Monitoring & Alerting:** Configure `/api/v1/health` uptime checks, structured JSON log aggregation, 5xx error alerts, and disk/DB usage alerts.
- [ ] **Legal Pages (Terms & Privacy):** Publish `/terms` and `/privacy` pages explaining quotation confidentiality, optional LLM consent, data retention, and deletion rights.
- [ ] **DEMO Data & Estimate Disclaimer Disclosure:** Clearly disclose on the landing page, estimate screens, company directory, and PDF/Excel reports whenever any `DEMO - UNVERIFIED` rates, `DEMO COMPANY` records, or `partial` estimates are displayed, and clarify that estimates are independent decision-support benchmarks (not binding quotes or legal/financial advice).

---

## 3. Paid Services Required for Public Launch (NOT Activated)

> **Policy:** None of the paid services below have been provisioned or activated. Explicit user approval is required before enabling any paid service.

| Category | Option / Provider | Expected Cost (from official pricing page) | Pricing Page URL | Retrieval Date |
| --- | --- | --- | --- | --- |
| **App Hosting (Backend + Frontend)** | **Render** (Web Services) | Free (`$0/mo`, spins down after 15m inactivity); **Starter** `$7/mo` (`0.5 CPU, 512 MB RAM`); **Standard** `$25/mo` (`1 CPU, 2 GB RAM`). Workspace: Hobby `$0/mo`, Pro `$25/mo`. | https://render.com/pricing | 2026-12-16 |
| **Managed PostgreSQL** | **Render Postgres** | Free (`$0/mo`, expires after 30 days, no backups); **Basic 256 MB** `$6/mo` (includes PITR); **Basic 1 GB** `$19/mo` + `$0.30/GB/mo` storage. | https://render.com/pricing | 2026-12-16 |
| **Alternative PaaS (App + Postgres)** | **Railway** | **Hobby** `$5/mo` (includes `$5` usage credit); **Pro** `$20/mo` (includes `$20` usage credit). Usage: RAM `$10/GB/mo`, CPU `$20/vCPU/mo`, Volume `$0.15/GB/mo`, Egress `$0.05/GB`. | https://railway.com/pricing | 2026-12-16 |
| **Custom Domain (`.com`)** | **Cloudflare Registrar** | At-cost wholesale pricing (`~$11.17/yr` for `.com`; exact live TLD fee shown in portal). | https://pricing.registrar.cloudflare.com/ | 2026-12-16 |
| **TLS / DNS / Basic DDoS** | **Cloudflare** (Free tier) | `$0/mo` for basic DNS + proxied TLS (paid add-ons: check pricing page). | https://www.cloudflare.com/plans/ | 2026-12-16 |
| **Monitoring / Error Tracking / Backups Storage** | External APM / S3-compatible off-site backups | **check pricing page** (depends on selected provider and retention volume). | check pricing page | 2026-12-16 |
