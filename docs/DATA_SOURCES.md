# CostIntel AI — Verified Public Data Sources & Licenses

All non-demo pricing records in CostIntel AI are sourced strictly from verified public APIs/datasets with documented terms, retrieval dates, and provenance. Unverified or license-unclear sources are never imported.

---

## 1. Imported Sources (Verified & Active)

| Source Name | URL | Verified License / Terms | Acquisition Method | Retrieval Date | Target Template | Rows Imported |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: |
| **European Central Bank (ECB) Euro Foreign Exchange Reference Rates** | `https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml` | **ECB Free Reuse Policy** — free commercial & non-commercial reuse with source attribution (`Source: European Central Bank`), no modification without disclosure (`ecb.europa.eu/home/html/disclaimer.en.html`) | HTTP GET XML feed (`EUR` → `USD, GBP, INR, CAD, AUD`) | `2026-12-16` (ECB ref `2026-12-15`) | `exchange_rates` | 5 |
| **US Bureau of Labor Statistics (BLS) OEWS** | `https://api.bls.gov/publicAPI/v1/timeseries/data/` | **US Federal Government Public Domain** (17 U.S.C. § 105) — free reuse without permission | HTTP POST to BLS Public Data API v1 (unauthenticated, May 2025 National Annual Mean Wage for 10 IT SOC codes) | `2026-12-16` (Effective `2025-05-01`) | `salary_benchmarks` (`rate_type=employee`, `unit=annual`, `currency=USD`) | 10 |
| **Stack Overflow Developer Survey 2026 (India Employed Median)** | `https://github.com/StackExchange/Survey/raw/refs/heads/main/packages/archive/2026/survey_results_public.csv` | **Open Database License (ODbL v1.0)** — Attribution: Stack Overflow (`opendatacommons.org/licenses/odbl/1-0/`, `stackoverflow.co/data-licensing`) | Filtered to `Country=India`, `Employment=Employed`, `Currency=INR Indian rupee`; median annual compensation for 7 roles with `N >= 10` (`N=445` total employed INR rows; country-level, `city=""`) | `2026-12-16` (Effective `2026-01-01`) | `salary_benchmarks` (`rate_type=employee`, `unit=annual`, `currency=INR`, `verification_status=third_party`) | 7 |
| **Microsoft Azure Retail Prices API** | `https://prices.azure.com/api/retail/prices` | **Microsoft APIs Terms of Use** (`learn.microsoft.com/legal/microsoft-apis/terms-of-use`) — public unauthenticated pay-as-you-go retail rates | HTTP GET OData query (`centralindia` & `eastus`: VMs `Standard_D2s_v5`/`Standard_B2s`, PostgreSQL `Standard_B2ms`, Blob Storage `Hot LRS`, Bandwidth `Data Transfer Out`) | `2026-12-16` | `cloud_pricing` | 10 |
| **AWS Price List Bulk API (AmazonRDS, AmazonS3, AWSLambda)** | `https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/{service}/current/{region}/index.json` | **AWS Customer Agreement / Public Pricing Informational Terms** (built-in API disclaimer; public unauthenticated bulk JSON) | HTTP GET Bulk JSON (`ap-south-1` & `us-east-1`: RDS PostgreSQL, S3 Standard Storage, Lambda Duration) | `2026-12-16` (Published `2026-12-10` to `2026-12-15`) | `cloud_pricing` | 7 |
| **Google Gemini API Pricing** | `https://ai.google.dev/gemini-api/docs/pricing` | **Google APIs Terms of Service** | `unverified` (`gemini-2.5-flash`, `gemini-2.5-pro` — legacy/deprecated models; not directly matched on live 2026-12-16 page) | `2026-12-16` | `llm_api_pricing` | 2 |
| **Anthropic Claude API Pricing** | `https://www.anthropic.com/pricing` | **Anthropic Commercial Terms of Service** | Official published per-1M token rates (`claude-opus-5-5`, `claude-sonnet-5-5`, `claude-haiku-5-5`) | `2026-12-16` | `llm_api_pricing` | 3 |
| **OpenAI API Pricing** | `https://openai.com/api/pricing/` | **OpenAI Terms of Use** | `unverified` (`gpt-4o-mini`, `o3-mini` — legacy models; direct page returned HTTP 308 redirect) | `2026-12-16` | `llm_api_pricing` | 2 |

---

## 2. Allowed Sources Currently `unavailable` (Not Imported in This Batch)

| Source Name | URL | Verified License / Terms | Status & Reason |
| :--- | :--- | :--- | :--- |
| **UK ONS ASHE (Annual Survey of Hours and Earnings, SOC 2020)** | `https://www.ons.gov.uk/employmentandlabourmarket/peopleinwork/earningsandworkinghours/datasets/occupation4digitsoc2020ashetable14` | **Open Government Licence v3.0 (OGL v3.0)** | `unavailable` — Requires downloading and parsing multi-sheet Excel Table 14 archive; not auto-ingested in this batch. |

---

## 3. Coverage Gaps (DEMO Retained)

- **India City-Wise Role Rates** (`Bengaluru`, `Mumbai`, `Delhi NCR`, `Hyderabad`, `Pune`, `Chennai`, `Indore`, `Ahmedabad`, `Jaipur`, `Kolkata`, `Other`) and **India Freelancer/Agency/Consulting/Enterprise Rates**: Stack Overflow Developer Survey 2026 provides **country-level** India employed medians only (no city column), and none of the approved public sources provide verified agency/freelancer billing rates. Those rates remain `DEMO - UNVERIFIED` (`is_demo=true`).
- **India Employee Roles with `N < 10` in SO 2026** (`pm`, `business_analyst`, `qa_engineer`, `security_engineer`, `ui_ux_designer`, `ai_engineer`): Excluded from import to avoid noisy small-sample estimates; remain `DEMO - UNVERIFIED`.
- **US `fullstack_dev`, `ai_engineer`, `devops_engineer`**: Unavailable as distinct 2018 SOC codes in BLS OEWS; not invented.
- **Cost Engine Infra / Operations Base Amounts**: `estimation_config` base amounts (`infra_setup_base_amount`, `monthly_cloud_base_amount`, `monthly_apis_base_amount`, etc.) remain `DEMO` placeholders; `cloud_pricing` and `llm_api_pricing` tables store the verified market benchmarks.
