# India Pricing Coverage & Gaps (Phase 4)

Last updated: 2026-12-16

## 1. Current Coverage Summary

- **Country-level `employee` rates (Stack Overflow Developer Survey 2026, ODbL attribution):**
  - Sourced (7 roles):
    1. `backend_dev`
    2. `data_engineer`
    3. `devops_engineer`
    4. `frontend_dev`
    5. `fullstack_dev`
    6. `ml_engineer`
    7. `solution_architect`
  - Missing (6 roles — sample size `N < 10`, marked unavailable / DEMO fallback only):
    1. `ai_engineer`
    2. `business_analyst`
    3. `pm`
    4. `qa_engineer`
    5. `security_engineer`
    6. `ui_ux_designer`

- **City-wise India Rates (`DEMO - UNVERIFIED`):**
  All 11 India city tiers currently use `DEMO - UNVERIFIED` placeholder rates across non-employee rate types:
  - `Bengaluru`, `Mumbai`, `Delhi NCR`, `Hyderabad`, `Pune`, `Chennai`, `Indore`, `Ahmedabad`, `Jaipur`, `Kolkata`, `Other`

- **Rate Types (`DEMO - UNVERIFIED`):**
  - `freelancer`: `DEMO - UNVERIFIED` (no verified city/role source imported yet)
  - `agency`: `DEMO - UNVERIFIED` (blocked until >= 3 consented vendor quotes per role + city are approved via the Quote-to-Rates pipeline)
  - `consulting`: `DEMO - UNVERIFIED`
  - `enterprise`: `DEMO - UNVERIFIED`

## 2. LLM API Pricing Verification Status (2026-12-16)

Tracked in `backend/data/real_sources/llm_api_pricing_official.csv`:
- `gemini-2.5-flash` — `unverified` (`https://ai.google.dev/gemini-api/docs/pricing`, 2026-12-16)
- `gemini-2.5-pro` — `unverified` (`https://ai.google.dev/gemini-api/docs/pricing`, 2026-12-16)
- `gpt-4o-mini` — `unverified` (`https://openai.com/api/pricing/`, 2026-12-16)
- `o3-mini` — `unverified` (`https://openai.com/api/pricing/`, 2026-12-16)

Rows remain `unverified` until exact per-token pricing matches the live official pricing page.

## 3. Collection Checklist (per `docs/VENDOR_QUOTATION_KIT.md`)

To replace `DEMO` agency/consulting/freelancer rates with sourced benchmarks:
1. Send the standardized `"AI customer support automation platform"` brief from `docs/VENDOR_QUOTATION_KIT.md` to IT/software/AI agencies and independent consultants across target Indian cities.
2. Require itemized breakdown:
   - Role-wise hours and hourly/daily rate (covering all 13 roles, especially the 6 missing roles: `ai_engineer`, `business_analyst`, `pm`, `qa_engineer`, `security_engineer`, `ui_ux_designer`)
   - Currency, unit (`hourly` or `annual`), and city
   - Separate GST/taxes, cloud/infra, and recurring monthly maintenance
3. Obtain explicit vendor consent (`consent_flag=true`) for anonymized rate benchmarking. Quotes without consent stay project-comparison only.
4. Import consented quotes via `backend/data/templates/india_pricing_rates.csv` (or `vendor_quote_rates.csv`) using Admin CSV Import (`dry_run=true` first, then commit).
5. Approve in Admin Quote-to-Rates staging; a `(role_code, city)` rate becomes `sourced` only once `>= 3` distinct consented vendors contribute.

## 4. CSV Import Format (`backend/data/templates/india_pricing_rates.csv`)

Required columns:
`role_code,region,city,rate_type,unit,currency,hourly_rate,source_name,source_url,collection_date,effective_date,verification_status,license,is_demo`

Validation rules enforced by `backend/app/services/csv_import.py`:
- `source_url`, `collection_date`, and `unit` (`hourly` or `annual`) are mandatory.
- `is_demo=False` is rejected unless `source_url` is a valid `http://` or `https://` URL.
- `verification_status` must be one of `verified`, `self_reported`, `third_party`, `estimated`, `unverified`.
