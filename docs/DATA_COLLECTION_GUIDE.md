# CostIntel AI — Data Collection & Governance Guide

## 1. Approved & Legal Sources
- **Exchange Rates:** European Central Bank (ECB) daily XML (`https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml`). Note: ECB states reference rates are for informational purposes; reuse terms are documented at `https://www.ecb.europa.eu/services/using-our-site/disclaimer/html/index.en.html`.
- **Cloud Infrastructure:** Microsoft Azure Retail Prices API (`centralindia`, `southindia`) and AWS Price List Bulk API (`ap-south-1`). GCP Billing runs only when `GCP_BILLING_API_KEY` is explicitly configured.
- **Salary Benchmarks:** Public government statistics (US BLS OEWS, UK ONS ASHE) and ODbL-licensed public surveys (Stack Overflow Developer Survey, labeled `third_party` with ODbL attribution).
- **Agency / Consulting / Freelancer Rates & Historical Actuals:** Direct consented vendor quotations (`docs/VENDOR_QUOTATION_KIT.md`) and anonymized completed project retrospectives (`consent_flag=true`).

## 2. Mandatory License & Provenance Rules
- Every imported record MUST carry `source_url`, `collection_date` / `retrieved_at`, `unit`, `currency`, and explicit `verification_status` (`verified`, `self_reported`, `third_party`, `estimated`, `unverified`).
- Survey or self-reported numbers must NEVER be labeled `verified` (use `third_party` or `self_reported`).
- Employee salary (`rate_type=employee`) and agency billing (`rate_type=agency`) must remain strictly separated.

## 3. Minimum Sample Thresholds
- **Vendor Benchmark Publication:** A `(role_code, city, rate_type)` bucket becomes `sourced` only when **`>= 3` distinct consented, admin-approved vendors** contribute. Below 3 samples, it remains `insufficient_data` / `DEMO`.
- **Phase 9 ML Training:** Blocked by `TrainingBlockedError` whenever `is_demo=True` rows exist or fewer than **`500` real non-demo records** exist.

## 4. What Must NEVER Be Done
- **Never scrape blocked platforms:** `ambitionbox.com`, `naukri.com`, `glassdoor.com`, `indeed.com`, `linkedin.com`, `clutch.co`, `upwork.com`, `fiverr.com`, `goodfirms.co` are hard-blocked in `backend/app/collectors/http.py`.
- **Never bypass logins, CAPTCHAs, or `robots.txt`:** If a source denies access or requires login, skip it and report it cleanly.
- **Never import vendor quotes without explicit consent** (`consent_flag=true`) into public or cross-org benchmarks.
- **Never import `EXAMPLE_ROW` template placeholders** (rejected by import validators).
