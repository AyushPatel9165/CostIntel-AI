# CostIntel AI — Verified Public Data Sources & Licenses

All non-demo pricing records in CostIntel AI are sourced strictly from verified public APIs/datasets with documented terms, retrieval dates, and provenance. Unverified or license-unclear sources are never imported.

---

## 1. Imported Sources (Verified & Active)

| Source Name | URL | Verified License / Terms | Acquisition Method | Retrieval Date | Target Template | Rows Imported |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: |
| **European Central Bank (ECB) Euro Foreign Exchange Reference Rates** | `https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml` | **ECB Free Reuse Policy** — free commercial & non-commercial reuse with source attribution (`Source: European Central Bank`), no modification without disclosure (`ecb.europa.eu/home/html/disclaimer.en.html`) | HTTP GET XML feed (`EUR` → `USD, GBP, INR, CAD, AUD`) | `2026-12-16` (ECB ref `2026-12-15`) | `exchange_rates` | 5 |
| **US Bureau of Labor Statistics (BLS) OEWS** | `https://api.bls.gov/publicAPI/v1/timeseries/data/` | **US Federal Government Public Domain** (17 U.S.C. § 105) — free reuse without permission | HTTP POST to BLS Public Data API v1 (unauthenticated, May 2025 National Annual Mean Wage for 10 IT SOC codes) | `2026-12-16` (Effective `2025-05-01`) | `salary_benchmarks` (`rate_type=employee`, `unit=annual`, `currency=USD`) | 10 |
| **Microsoft Azure Retail Prices API** | `https://prices.azure.com/api/retail/prices` | **Microsoft APIs Terms of Use** (`learn.microsoft.com/legal/microsoft-apis/terms-of-use`) — public unauthenticated pay-as-you-go retail rates | HTTP GET OData query (`centralindia` & `eastus` VMs + PostgreSQL) | `2026-12-16` | `cloud_pricing` | 4 |
| **AWS Price List Bulk API (AmazonRDS)** | `https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonRDS/current/{region}/index.json` | **AWS Customer Agreement / Public Pricing Informational Terms** (built-in API disclaimer; public unauthenticated bulk JSON) | HTTP GET Bulk JSON (`ap-south-1` & `us-east-1` PostgreSQL `db.t4g.medium`, `db.t3.medium`) | `2026-12-16` (Published `2026-12-15`) | `cloud_pricing` | 4 |

---

## 2. Allowed Sources Currently `unavailable` (Not Imported in This Batch)

| Source Name | URL | Verified License / Terms | Status & Reason |
| :--- | :--- | :--- | :--- |
| **UK ONS ASHE (Annual Survey of Hours and Earnings, SOC 2020)** | `https://www.ons.gov.uk/employmentandlabourmarket/peopleinwork/earningsandworkinghours/datasets/occupation4digitsoc2020ashetable14` | **Open Government Licence v3.0 (OGL v3.0)** | `unavailable` — Requires downloading and parsing multi-sheet Excel Table 14 archive; not auto-ingested in this batch. |
| **Stack Overflow Developer Survey** | `https://survey.stackoverflow.co/` | **Open Database License (ODbL v1.0)** (Attribution required) | `unavailable` — Raw survey archive (~100+ MB zip) not downloaded in this batch. |

---

## 3. Coverage Gaps (DEMO Retained)

- **India City-Wise Role Rates** (`Bengaluru`, `Mumbai`, `Delhi NCR`, `Hyderabad`, `Pune`, `Chennai`, `Indore`, `Ahmedabad`, `Jaipur`, `Kolkata`, `Other`): **None** of the 6 approved public sources above publish verified city-wise Indian developer compensation or agency/freelancer billing rates. Per project policy, no numbers were invented; all India city-wise and agency/freelancer/consulting/enterprise rates remain labeled `DEMO - UNVERIFIED` (`is_demo=true`).
- **US `fullstack_dev`, `ai_engineer`, `devops_engineer`**: Unavailable as distinct 2018 SOC codes in BLS OEWS; not invented.
- **US Salary (`rate_type=employee`) vs Agency Rates**: US BLS OEWS records are strictly stored with `rate_type=employee` and `unit=annual` (never mixed into `agency` billing rates).
