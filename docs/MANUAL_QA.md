# CostIntel AI — Manual QA Checklist

This checklist verifies all **16 Final Acceptance Criteria** (Section 20 of `docs/PROJECT_SPEC.md`) plus **10 critical edge cases** in a live browser.

> **Note:** Replace `example.invalid` test emails with any dummy non-real address when testing locally. Do not enter real personal phone numbers or confidential vendor contacts in public test environments.

---

## Prerequisites

1. Start the application:
   - **Local (without Docker):** `.\run-local.ps1`
   - **Or Docker Compose:** `docker compose up -d`
2. Open the frontend at `http://localhost:3000` (backend API at `http://localhost:8000`).

---

## Part A: 16 Acceptance Criteria (Browser Walkthrough)

| # | Criterion | Step-by-Step Browser Actions | Expected Result |
| --- | --- | --- | --- |
| 1 | **Register and log in** | 1. Open `/register`.<br>2. Enter organization name, full name, email (`qa-user@example.invalid`), and a strong password.<br>3. Submit, verify redirect/login, then log out and log back in at `/login`. | Account is created, user is authenticated via `httpOnly` cookie + CSRF token, redirected to `/dashboard`, and stays logged in across page refresh. |
| 2 | **Create a project** | 1. Navigate to `/projects/new` (or click **New Project** from `/dashboard` or `/projects`).<br>2. Fill in project title, category (e.g., `AI & Automation`), region (`India`), city (`Bengaluru`), and description.<br>3. Submit. | Project is created and saved under the user's organization; user is routed to the project/estimator/builder flow and the project appears in `/projects`. |
| 3 | **Describe requirements using natural language** | 1. Open `/projects/builder`.<br>2. Enter a natural-language project description (e.g., *"Build an AI customer support automation platform with CRM integration and admin dashboard for ~500 users"*).<br>3. Note the free-tier LLM notice if Gemini is active, then click **Analyze Requirements**. | Structured requirements appear (category, objective, modules, user roles, integrations, security, complexity) along with `missing_fields` and `follow_up_questions`. |
| 4 | **Chat with AI Project Cost Consultant** | 1. Open `/chat`.<br>2. Click **New Chat**, optionally select a project in the context panel.<br>3. Ask *"How much will an AI customer support platform cost in Bengaluru?"* | Assistant streams a response, asks clarifying questions or invokes the deterministic cost engine, and cites sources/estimate IDs for every number (no fabricated prices). |
| 5 | **Receive structured requirements and scope** | 1. In `/projects/builder`, answer follow-up questions or edit extracted modules.<br>2. Click **Generate Scope** / open `/projects/[id]/scope`. | Work Breakdown Structure (WBS) tasks appear with role, complexity, dependencies, and deterministic hours; user can edit scope items. |
| 6 | **Get an independent cost estimate** | 1. From `/projects/new` or `/projects/[id]/scope`, click **Get Estimate**.<br>2. Wait for `/estimates/[id]` to load. | Three scenarios load: **Minimum Reasonable**, **Expected / Fair Market**, and **Premium / Enterprise**, with timeline, monthly operating cost, annual cost, and confidence/coverage metadata. |
| 7 | **See complete cost calculations** | 1. On `/estimates/[id]`, inspect the component chart and breakdown.<br>2. Open `/estimates/[id]/breakdown`. | Role-wise hours × regional hourly rates, infra, licenses, QA, PM, deployment, contingency, taxes, documented multiplier justifications, and source/DEMO status are displayed transparently. |
| 8 | **Understand India-specific and global pricing** | 1. Open `/benchmarks` and `/data-sources`.<br>2. Filter by Region (`India` vs `United States`), City (`Bengaluru`, `Mumbai`, `Delhi NCR`, etc.), Role, and Rate Type (`employee` vs `agency`). | Distinct rates and currencies (`INR`, `USD`, etc.) display separately without mixing employee salaries with agency billing rates; each row shows source, last updated, and verification/unverified badge. |
| 9 | **Discover relevant IT and automation companies** | 1. Open `/companies`.<br>2. Filter by category, technology, country, or city. | Matching companies appear as cards with clearly labeled `DEMO` badges (for seeded demo companies) and verification status; unverified companies are never shown as Verified. |
| 10 | **View detailed company profiles** | 1. Click any company card from `/companies` to open `/companies/[id]`. | Full profile displays services, locations, portfolio, reviews, certifications, provenance badges (`verified` / `self_reported` / `third_party` / `estimated` / `unavailable`), source URLs, and retrieval dates. |
| 11 | **Compare multiple companies** | 1. Open `/companies/compare`.<br>2. Select 2–5 companies to compare side by side. | Comparison matrix shows specialization, capabilities, location, review credibility, and explainable weighted scores + data coverage % (missing data is marked unknown, not penalized). |
| 12 | **Upload vendor quotations** | 1. Open `/projects/[id]/quotations/upload`.<br>2. Select a project quotation file (PDF, DOCX, XLSX, CSV, PNG, or JPG), check/uncheck LLM consent, and submit. | File passes type/size/magic-byte validation, extracts structured fields (`not found` where absent), and redirects to `/projects/[id]/quotations/[qid]`. |
| 13 | **Analyze pricing differences** | 1. Open `/projects/[id]/quotations/[qid]`.<br>2. Compare the vendor quote against the project's independent estimate. | Side-by-side comparison shows quoted vs independent expected cost, percentage variance, and neutral, evidence-backed findings (no "fraud/scam" wording). |
| 14 | **Identify missing deliverables and hidden costs** | 1. On `/projects/[id]/quotations/[qid]` and `/projects/[id]/risks`, review all risk findings. | Missing testing/security/documentation/deployment/maintenance, hidden recurring charges, unclear scope, or unusually low/high totals are flagged with severity, evidence, and suggested vendor questions. |
| 15 | **Generate professional reports** | 1. Open `/projects/[id]/reports`.<br>2. Click **Download PDF Report** and **Download Excel Report**. | Both `.pdf` and `.xlsx` files download cleanly and include overview, scope, cost breakdown, monthly/annual costs, assumptions, confidence, DEMO/partial warnings (if applicable), and source references. |
| 16 | **Save and revisit previous projects and conversations** | 1. Open `/projects` and `/chat/history`.<br>2. Search/filter and click a previously saved project or chat thread. | Saved projects, estimates, quotations, and chat histories reload intact from the database for the user's organization. |

---

## Part B: 10 Critical Edge Cases

| # | Edge Case | How to Test | Expected Result |
| --- | --- | --- | --- |
| 1 | **Empty DB (`khali DB`)** | Log in with a brand-new organization that has 0 projects, 0 estimates, and 0 chats, then visit `/dashboard`, `/projects`, and `/chat/history`. | No hardcoded/fake numbers or charts appear. Helpful empty states and onboarding CTAs (*Create First Project*, *Open AI Consultant*) are displayed cleanly. |
| 2 | **Partial Estimate (`partial estimate`)** | Generate an estimate for a category/city/rate_type combination where one or more required roles have no rate in the DB (e.g., `India` + `agency` rates where roles are unavailable). | Estimate is marked `partial`, missing roles are listed explicitly (never silently priced at `0.00/hr`), a prominent warning appears near the total, in the PDF report's first page, and in the first sentence of chatbot responses. |
| 3 | **Quotation Without LLM Consent (`bina consent quote`)** | On `/projects/[id]/quotations/upload`, leave the LLM consent checkbox **unchecked** and upload a quotation PDF/DOCX. | No text is sent to any external LLM. Extraction runs via `RULES_ONLY` local parser, missing fields remain `not found`, and manual editing remains available. |
| 4 | **Invalid File Type (`galat file type`)** | Rename a `.txt` or `.exe` script to `fake.pdf` and try uploading on `/projects/[id]/quotations/upload`. | Upload is rejected with HTTP `400` / clear UI error because magic-byte verification fails (file extension alone is never trusted). |
| 5 | **Oversize File (`bada file`)** | Try uploading a file larger than the configured upload limit (e.g., `> 10 MB`). | Upload is rejected cleanly with HTTP `413` / `400` and a user-friendly size-limit error message; server does not crash or hang. |
| 6 | **Cross-Organization Link (`dusre org ka link`)** | Create User A (Org A) and User B (Org B). As User B, paste User A's URL for `/estimates/[id]`, `/projects/[id]/quotations/[qid]`, `/projects/[id]/reports`, or `/chat?id=...`. | Backend returns `403 Forbidden` or `404 Not Found`; User B cannot view, download, or modify any Org A project, estimate, quotation, report, or chat. |
| 7 | **Expired / Logged-Out Session (`expired login`)** | Log in, then click **Logout** (or clear cookies/wait for token expiry), and try visiting `/dashboard` or submitting an action. | Protected API returns `401 Unauthorized` and UI redirects cleanly to `/login` without exposing stale private data. |
| 8 | **Rate Limiting (`rate-limit`)** | Send rapid repeated requests to `/api/v1/auth/login` (e.g., >10 failed attempts quickly) or `/api/v1/chat/...` / upload endpoints. | Backend returns HTTP `429 Too Many Requests` with a clear retry message instead of allowing brute-force or abuse. |
| 9 | **Mobile Width (`375px`)** | Open Chrome DevTools Device Toolbar at `375x812` and visit `/`, `/dashboard`, `/projects/new`, `/estimates/[id]`, `/chat`, `/companies`, `/benchmarks`. | No horizontal page overflow (`scrollWidth <= innerWidth`), navigation collapses into a usable mobile menu/drawer, tables scroll horizontally inside containers, and buttons remain tappable. |
| 10 | **DEMO Company (`DEMO company`)** | Open `/companies` and `/companies/[id]` for any seeded `DEMO COMPANY`. | Clear `DEMO` badge is visible on both list card and profile page; verification status does **not** display as `Verified`; source provenance and `is_demo` warnings are preserved. |
