# Phase 9 ML Dataset Inventory (Research Only — No Downloads, No Training)

**Status:** Research & inventory only. **No datasets were downloaded, and no ML models were trained** (Phase 9 remains skipped).  
**Retrieval Date:** 2026-12-16  
**Verification Rule:** Only metadata directly observed on dataset pages (via Zenodo record metadata API, without downloading dataset files) is recorded below. Any field not present on the dataset page or where the page timed out is marked **`UNVERIFIED`**.

---

## 1. Public Software Effort Estimation Datasets Reviewed

| Dataset Name | Source URL | License (from page) | Publication / Reference Date | Records | Columns / Features (from page) | Target Variable | Applicable to Modern AI / SaaS Projects? |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **nasa93** | https://zenodo.org/records/268419 | `CC-BY-4.0` | `2008-02-08` (Zenodo record) | `UNVERIFIED` (description fetch timed out) | `UNVERIFIED` (description fetch timed out) | `UNVERIFIED` | **No** — legacy aerospace/NASA projects; pre-cloud, pre-LLM era. |
| **China: Effort Estimation Dataset** | https://zenodo.org/records/268446 | `CC-BY-4.0` | `2010-04-25` (Zenodo record) | `UNVERIFIED` (not listed on Zenodo metadata page; file not downloaded) | FunctionPoints metrics (exact column list `UNVERIFIED` without downloading file) | Effort estimation (`UNVERIFIED` unit on page) | **No** — 2010 Function Point metrics do not capture LLM/RAG, cloud-native SaaS, or modern role splits. |
| **Effort Estimation: Maxwell** | https://zenodo.org/records/268461 | `CC-BY-4.0` | `2009-03-21` (Zenodo record); cites Maxwell (2002) | `UNVERIFIED` (not listed on Zenodo metadata page; file not downloaded) | `UNVERIFIED` (cites 2002 software manager statistics / 2005–2009 papers) | Effort estimation (`UNVERIFIED` unit on page) | **No** — 2002-era banking/enterprise software; lacks modern AI/cloud stacks. |
| **kemerer** | https://zenodo.org/records/268464 | `CC-BY-4.0` | `2010-04-20` (Zenodo record) | `UNVERIFIED` (description is empty on page) | `UNVERIFIED` | `UNVERIFIED` | **No** — legacy mainframe/DP era benchmark. |
| **Effort Estimation: Albrecht** | https://zenodo.org/records/268467 | `CC-BY-4.0` | `2010-04-20` (Zenodo record); cites Albrecht & Gaffney (1983) | `UNVERIFIED` (not listed on Zenodo metadata page; file not downloaded) | `UNVERIFIED` (cites 1983 IEEE TSE Function / SLOC paper) | Development effort (`UNVERIFIED` unit on page) | **No** — 1983 Function Points / SLOC data is obsolete for modern AI/SaaS estimation. |
| **Effort Estimation: openeffort** | https://zenodo.org/records/268455 | `CC-BY-4.0` | `2015-03-11` (Zenodo record) | `UNVERIFIED` (description fetch timed out) | `UNVERIFIED` | `UNVERIFIED` | **No** — 2015 archive; predates GenAI/LLM/RAG and modern cloud-native workflows. |
| **cocomo81** | Zenodo search timed out | `UNVERIFIED` | `UNVERIFIED` | `UNVERIFIED` | `UNVERIFIED` | `UNVERIFIED` | **No** — 1981 COCOMO era waterfall projects. |

---

## 2. Assessment: Is Training Phase 9 ML Models Sensible Right Now?

### Verdict: **No — Do NOT train ML models yet.**

1. **Domain & Era Mismatch:** The public benchmarks above span **1983–2015** and measure legacy software using Function Points or KSLOC. They contain **zero signal** on modern SaaS, Next.js/FastAPI stacks, LLM/RAG pipelines, agent orchestration, cloud GPU/API costs, or India city-specific (`Bengaluru`, `Mumbai`, `Delhi NCR`, etc.) employee vs. agency billing rates.
2. **Small Sample Size & Overfitting Risk:** Even across all historical PROMISE/Zenodo datasets combined, sample counts are small and schemas are incompatible (mixing Function Points, COCOMO ratings, and heterogeneous effort units).
3. **Trust & Accuracy Principle:** Per `docs/PROJECT_SPEC.md` Section 9 (*"Do not pretend models are trained if no appropriate dataset is available. Start with deterministic estimation and sourced benchmarks."*), the deterministic engine is far more transparent, auditable, and accurate than an ML model trained on obsolete data.

### Minimum Data Required Before Phase 9 Training Becomes Sensible
- **Volume:** At least **500–1,000+ validated, post-2022 completed project records** across target categories (Web/SaaS, AI/Automation, Data Engineering, Cloud/DevOps).
- **Required Schema Consistency:** Structured modules/integrations, complexity/security tiers, actual role-wise hours, actual timeline weeks, region/city, engagement type (`employee` vs `agency`/`freelancer`), currency with timestamp, and actual delivered cost (collected with explicit consent via anonymized vendor quotes and completed project actuals).
- **Validation Readiness:** Enough temporal spread for time-based train/test splits without data leakage, plus baseline comparison against the deterministic engine (MAE, RMSE, R², WAPE).


## How 500+ Real Non-Demo Records Will Be Collected (Phase 9 Readiness)

Training in `backend/app/ml/dataset_loader.py` is strictly blocked (`TrainingBlockedError`) whenever any `is_demo=True` row is present or fewer than `500` real non-demo records exist. To reach `>= 500` verified records without fabricating data:

1. **Consented Vendor Quotations (`docs/VENDOR_QUOTATION_KIT.md`):**
   Collect itemized vendor quotes with explicit `consent_flag=true` across standardized project briefs, extracting role-wise hours, rates, modules, integrations, and total cost.
2. **Completed Project Actuals & Post-Mortems:**
   Record actual delivered effort (hours by role), actual cloud/API spend, and final project cost from real client engagements once completed.
3. **Verified Historical Benchmarks (ODbL / CC-BY / Public Academic Datasets):**
   Ingest only modern software/IT/SaaS datasets whose license is explicitly verified (`UNVERIFIED` licenses remain excluded) and whose features map cleanly to `module_count`, `integration_count`, `complexity`, and `security_level`.
4. **Advisory-Only Contract:**
   Even after `>= 500` real records are collected and a model is registered in `ml_model_versions`, predictions are surfaced strictly as an `"ML suggestion"` and never override the deterministic costing engine.
