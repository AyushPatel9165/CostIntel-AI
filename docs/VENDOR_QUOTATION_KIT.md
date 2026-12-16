# Vendor Quotation Kit — AI Customer Support Automation Platform

Use this standardized kit when requesting quotations from IT agencies, consulting firms, or enterprise vendors so every quote is comparable against CostIntel AI's independent WBS estimate.

---

## 1. Standard Project Brief: AI Customer Support Automation Platform

### 1.1 Business Objective
Build a multi-tenant **AI Customer Support Automation Platform** that ingests product documentation and historical tickets, triages incoming customer queries via RAG and agentic workflows, drafts or auto-resolves L1 tickets with citations, escalates complex cases to human agents with suggested replies, and tracks SLA/CSAT analytics.

### 1.2 User Roles
1. **End Customer** (Web widget / portal user submitting tickets and chatting with AI assistant)
2. **Support Agent (L1/L2)** (Reviews AI drafts, handles escalated tickets, views customer context)
3. **Support Team Lead / QA Reviewer** (Audits AI accuracy, manages knowledge base approvals)
4. **Tenant Organization Admin** (Configures integrations, SLAs, billing/usage limits, RBAC)
5. **Platform Super-Admin / Security Officer** (Monitors audit logs, compliance, system health)

### 1.3 Functional Scope (Designed to Engage All 13 Technical Roles)
| Module / Deliverable | Primary Role(s) |
| :--- | :--- |
| Requirements discovery, SLA mapping, user stories | `business_analyst` |
| Sprint planning, risk tracking, vendor/client governance | `pm` |
| Multi-tenant system architecture, data & security blueprint | `solution_architect` |
| Customer widget, agent inbox, admin console wireframes & design system | `ui_ux_designer` |
| Customer chat portal, agent triage dashboard, analytics UI | `frontend_dev` |
| Ticket workflow APIs, RBAC, webhooks, billing/usage metering | `backend_dev` |
| End-to-end integration of shared portal/admin flows & APIs | `fullstack_dev` |
| Ticket/CRM ingestion ETL pipelines, warehouse schema, analytics sync | `data_engineer` |
| Intent classification, priority/escalation scoring, evaluation metrics | `ml_engineer` |
| RAG retrieval pipeline, prompt orchestration, citation & hallucination guardrails | `ai_engineer` |
| Docker/Kubernetes CI/CD, IaC, observability (logs, metrics, alerts) | `devops_engineer` |
| Automated unit/integration/E2E testing, load & regression QA | `qa_engineer` |
| Threat modeling, PII redaction, OWASP hardening, SAST/DAST & pen-test readiness | `security_engineer` |

### 1.4 External Integrations
- **CRM / Helpdesk**: Zendesk or Freshdesk + HubSpot/Salesforce bi-directional ticket sync
- **Messaging Channels**: Email (IMAP/SMTP), Web Chat Widget, WhatsApp Business / Slack webhook
- **Identity**: SSO / OAuth2 / SAML 2.0
- **LLM & Embeddings**: Configurable provider abstraction (cloud API or self-hosted)

### 1.5 Expected Volume & Non-Functional Requirements
- **Volume**: 50,000 monthly support tickets; 100,000 knowledge base chunks; 500 concurrent support agents.
- **Security**: Encryption in transit (TLS 1.3) and at rest (AES-256), tenant-level data isolation, PII masking before external LLM calls, immutable audit logs, SOC 2 / ISO 27001 aligned controls.
- **Deployment**: Containerized production deployment (AWS `ap-south-1` or Azure `centralindia`), zero-downtime CI/CD, automated daily backups, staging + production environments.
- **Maintenance & Support**: 12-month post-launch bug-fix warranty, L2/L3 SLA support, monthly dependency/security patching, LLM prompt/eval drift checks.

---

## 2. Vendor Email Template (English + Hinglish)

### English Template
**Subject:** Request for Quotation (RFQ): AI Customer Support Automation Platform

Dear [Vendor Name / Team],

We are inviting your organization to submit a detailed technical and commercial quotation for building an **AI Customer Support Automation Platform** based on the attached Standard Project Brief.

**Purpose of This Request:**
1. To evaluate your proposed scope, architecture, timeline, and total cost against our project requirements.
2. *(Optional, only with your explicit written consent below)* To include **strictly anonymized** role-wise hourly/daily rate statistics (aggregated across 3+ vendors with zero company names or identifying details) in our internal market rate benchmarking.

**Required Quote Format:**
Please provide your response in **PDF, DOCX, XLSX, or CSV** format following the attached **Quote Response Checklist** (role-wise hours, role-wise rates, infrastructure, recurring costs, exclusions, warranty, maintenance, and taxes separated clearly).

Please also confirm whether you grant consent for anonymized rate benchmarking by signing/checking the **Benchmarking Consent** statement below.

Best regards,
[Your Name / Organization]

---

### Hinglish Template
**Subject:** Quotation Request: AI Customer Support Automation Platform

Namaste [Vendor Name / Team],

Hum ek **AI Customer Support Automation Platform** build karne ke liye aapki team se detailed quotation request kar rahe hain. Saath me Standard Project Brief attach hai taaki sabhi vendors ko bilkul same scope mile.

**Ye Quote Kis Liye Maanga Ja Raha Hai:**
1. Aapka proposed scope, timeline, team structure aur total cost evaluate karne ke liye.
2. *(Sirf aapki explicit permission ke saath)* Aapke role-wise rates ko **strictly anonymized** tareeke se (bina company ka naam dikhaye, kam se kam 3 vendors ke saath aggregate karke) market rate benchmarking me use karne ke liye.

**Quote Format:**
Kripya apna quotation **PDF, DOCX, XLSX ya CSV** format me bhejein aur neeche di gayi **Quote Response Checklist** ke saare points (role-wise hours, hourly/daily rate, infra, recurring charges, exclusions, warranty, maintenance, aur GST/taxes alag se) zaroor cover karein.

Kripya neeche diye gaye **Consent Statement** par apni permission (Yes/No) zaroor mark karein.

Dhanyawad,
[Aapka Naam / Organization]

---

## 3. Quote Response Checklist
Every vendor quotation should explicitly itemize:
- [ ] **Role-wise Hours** for each of the 13 roles (or explicit note if a role is not included)
- [ ] **Role-wise Hourly / Daily Rate** and currency (`INR` / `USD` / etc.)
- [ ] **Total One-Time Development Cost**
- [ ] **Delivery Timeline** (weeks / milestones)
- [ ] **Proposed Team Size & Composition** (full-time vs part-time allocation)
- [ ] **Technology Stack** (frontend, backend, database, vector DB, LLM/orchestration)
- [ ] **Infrastructure Setup & Monthly Cloud / LLM API Recurring Charges**
- [ ] **Third-Party Licenses & Subscriptions**
- [ ] **Exclusions** (what is explicitly out of scope)
- [ ] **Warranty Period & Defect-Fix Terms**
- [ ] **Post-Launch Support & Maintenance** (annual/monthly retainer & SLA)
- [ ] **Payment Terms & Milestone Schedule**
- [ ] **Taxes** (explicitly state whether GST / VAT is included or excluded, with rate %)

---

## 4. Vendor Benchmarking Consent Text

> **Anonymized Rate Benchmarking Consent (Optional):**
>
> `[ ] YES, we grant permission` / `[ ] NO, use for project comparison only`
>
> By selecting **YES**, [Vendor Name] authorizes [Client Organization] and CostIntel AI to include **anonymized** role-wise hourly/daily rate figures extracted from this quotation in aggregate market rate benchmarks.
> - Company name, contact details, client references, and proprietary proposal text will **never** be published or linked to any benchmark rate.
> - Rates are only published into benchmark tables after admin review and aggregation across **at least 3 distinct vendors** (`N >= 3`).
> - Selecting **NO** does **not** affect quote evaluation; without explicit **YES** consent, this quotation will be used **strictly for private project comparison** and will **never** enter any benchmark dataset.
