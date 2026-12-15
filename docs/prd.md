# CostIntel AI — Product Requirements Document

**Status:** Living product brief  
**Last reviewed:** 2026-12-15  
**Detailed specifications:** [PROJECT_SPEC.md](./PROJECT_SPEC.md)  
**Delivery plan:** [phases.md](./phases.md)

## 1. Product summary

CostIntel AI helps organizations understand what an IT, software, AI, cloud, data, or cybersecurity project should reasonably cost before they select a supplier. It creates an independent, explainable estimate from project scope and traceable pricing inputs, then helps users compare companies and vendor quotations against that estimate.

The product is not a vendor quote calculator: a vendor's price must never determine the independent benchmark.

## 2. Problem and opportunity

Buyers often receive estimates that are difficult to compare: scope differs, recurring costs are unclear, assumptions are missing, and market-rate sources may be stale or unverified. Smaller teams may not have an independent technical and procurement specialist to identify those gaps.

CostIntel AI provides a structured workflow for turning project descriptions into reviewable scope, transparent cost scenarios, and evidence-based comparisons.

## 3. Target users

| User | Need |
| --- | --- |
| Business owner or project sponsor | Understand the likely budget, timeline, operating costs, and major assumptions before committing. |
| Procurement or finance team | Compare quotations consistently and identify exclusions, recurring charges, or scope gaps. |
| Product, engineering, or IT lead | Turn an early project idea into requirements, modules, tasks, roles, and delivery risks. |
| Consultant or analyst | Prepare traceable benchmarks and explain an estimate to a client. |
| Organization administrator | Manage team access, project data, audit history, and organization settings. |
| Data administrator | Maintain pricing datasets, company records, sources, and verification status. |

## 4. Product goals

1. Produce independent, bottom-up cost estimates with explicit assumptions and data coverage.
2. Keep cost calculations deterministic and reproducible.
3. Help users create and revise structured project scope.
4. Make market data provenance, currency, region, freshness, and verification visible.
5. Compare company profiles and supplier quotations without unsupported rankings or accusations.
6. Protect organization data, uploaded documents, and credentials.
7. Provide a usable workflow from project creation through analysis and reporting.

## 5. Non-goals and guardrails

- Do not let an LLM invent, calculate, or silently change cost figures.
- Do not treat a vendor quotation as the fair-market estimate.
- Do not fabricate company facts, reviews, certifications, market rates, or model performance.
- Do not label a vendor fraudulent based only on price variance.
- Do not claim ML predictions are trained or validated without suitable historical data.
- Do not activate paid services or send customer data to an external provider without explicit approval and any required user consent.
- Do not present demo records as verified production data.

## 6. Core user journeys

### A. Estimate a project

1. User registers or signs in and creates a project.
2. User describes the business objective, scope, region, currency, and constraints.
3. Requirement analysis returns structured fields and follow-up questions for unknowns.
4. User reviews and edits the scope and work breakdown structure.
5. The deterministic engine calculates scenarios from approved rates and documented rules.
6. User reviews effort, roles, cost components, recurring costs, assumptions, confidence, and sources.
7. User saves the project and may export a report.

### B. Compare a quotation

1. User uploads a supplier document to an authorized project.
2. The system validates and extracts the document within configured safety and consent boundaries.
3. The quotation is compared with the independent estimate.
4. The system highlights evidence-backed differences, exclusions, recurring charges, and missing details.
5. User reviews the findings and exports or shares an authorized report.

### C. Discover companies and ask questions

1. User filters company records and reviews their provenance and verification status.
2. User compares relevant companies using explainable criteria.
3. User asks the cost consultant about the project, estimate, or evidence-backed records.
4. The assistant cites retrieved data and deterministic tool results; unknown information remains unknown.

## 7. Functional requirements

| ID | Requirement | Acceptance evidence |
| --- | --- | --- |
| FR-01 | Account, organization, authentication, and role-based access | Users can register/sign in; protected operations enforce role and organization access. |
| FR-02 | Project and requirement management | Users can create projects, structure requirements, identify unknowns, and revise scope. |
| FR-03 | Independent cost estimation | The service returns documented scenarios and itemized components from deterministic calculations and traceable inputs. |
| FR-04 | Pricing and data management | Authorized administrators can maintain pricing records and imports with provenance, validation, and status. |
| FR-05 | Company intelligence | Users can search and compare records while seeing source and verification state; absent information is not fabricated. |
| FR-06 | Quotation analysis | Authorized users can upload, inspect, and compare supplier quotations with org-isolated storage and explainable findings. |
| FR-07 | Cost consultant | The assistant can ask clarifying questions and use approved tools without independently producing cost figures. |
| FR-08 | Verified-source retrieval | Search results and generated claims expose supporting source references when available. |
| FR-09 | Dashboard and reports | Users can review real organization-scoped data and export supported report formats. |
| FR-10 | Administration and audit | Authorized staff can manage governance data and review audit events. |

## 8. Quality requirements

- **Security:** Validate inputs, hash passwords, enforce RBAC and organization isolation, protect secrets, restrict uploads, and audit sensitive actions.
- **Privacy:** Keep private uploads private; do not send them to external AI services without explicit consent and approval.
- **Explainability:** Show assumptions, units, source dates, confidence/data coverage, and component-level calculations.
- **Reliability:** Validate at API boundaries, handle failures explicitly, and provide useful loading, empty, and error states.
- **Accessibility:** Use semantic controls, keyboard-operable interactions, sufficient contrast, and labels for charts and status indicators.
- **Maintainability:** Keep API, domain services, persistence, schemas, and UI responsibilities separate; use migrations for schema changes.
- **Responsive UX:** Support the dashboard and core workflows on desktop and narrow screens.

## 9. Success measures

Evaluate product quality using:

- The proportion of displayed estimate components traceable to a documented rule or pricing record.
- Completion of the project-to-estimate and quotation-to-analysis journeys without manual database intervention.
- Passing organization-isolation and authorization tests.
- Successful report generation from real persisted project data.
- Visible handling of missing, stale, demo, and unverified data.

Set numeric targets only after establishing a baseline from real usage; do not invent performance or accuracy claims.

## 10. Scope and source of truth

The current implementation status is recorded in [phases.md](./phases.md) and summarized in [README.md](../README.md). Detailed domain rules, acceptance criteria, and technical requirements remain in [PROJECT_SPEC.md](./PROJECT_SPEC.md). If this brief conflicts with the detailed specification or implementation, document the discrepancy and resolve it before expanding scope.
