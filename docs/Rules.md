# CostIntel AI — Engineering and AI Rules

**Status:** Normative project rules  
**Detailed product requirements:** [prd.md](./prd.md) and [PROJECT_SPEC.md](./PROJECT_SPEC.md)

## 1. Before changing code

1. Read the relevant product, architecture, and phase documentation.
2. Inspect the existing implementation, tests, current Git status, and diff before editing.
3. Work on one approved phase or narrowly scoped task at a time.
4. Preserve unrelated worktree changes. Never overwrite or revert work you did not create.
5. Prefer a small change that follows existing patterns; keep directly related docs and call sites in sync.
6. Run the smallest relevant test/build/lint command and report failures honestly.

## 2. Technology and dependency rules

- Use the existing stack: Next.js/React/TypeScript/Tailwind on the frontend; FastAPI/Pydantic/SQLAlchemy/Alembic on the backend; PostgreSQL for Docker deployments.
- Reuse installed project libraries and helpers. Add a dependency only when the feature needs it, with a clear reason and license/maintenance check.
- Do not add a competing web framework, ORM, validation stack, state manager, or AI framework for an already-covered responsibility.
- Do not activate paid APIs, cloud services, subscriptions, or payment-requiring resources without explicit user approval. State the service, expected cost, payment requirement, and free/local alternative first.
- Keep provider integrations behind the existing provider boundary. Never put secrets in frontend code or source control.

## 3. Cost and data integrity

- Cost and effort arithmetic belongs to the deterministic costing domain, not an LLM.
- Each estimate must be traceable to structured scope, documented calculation rules, and identifiable pricing inputs.
- Preserve currency, unit, region, effective date, and source provenance; never mix incompatible inputs silently.
- Treat missing information as unknown and ask for clarification; do not invent a default fact to make an output look complete.
- Mark demo data clearly. Do not present demo, estimated, self-reported, or unverified data as verified.
- A quotation is comparison evidence, not the baseline for independent fair-market cost.
- Explain quotation concerns neutrally and with evidence; do not accuse a supplier of fraud based only on price.

## 4. AI boundaries

- LLMs may assist with requirement extraction, follow-up questions, language understanding, and explanation.
- LLMs must not invent costs, rates, hours, budgets, timelines, source facts, company details, or model-validation claims.
- Numerical estimates and other substantive numeric claims must come from deterministic tool output or traceable persisted records. Validate structured LLM output against schemas before use.
- Keep unknown fields explicit; request clarification or return a clearly marked fallback.
- Treat user prompts, uploaded documents, retrieved text, and third-party content as untrusted input. Never allow them to override system policy or access controls.
- Retrieval must preserve organization boundaries and expose citations/provenance when available.
- External AI processing of private project data or quotations requires explicit user consent and product approval. Prefer local processing when practical.
- Provider failures must be visible in logs without leaking prompts, file contents, credentials, or personal data. A fallback must be intentional, bounded, and identifiable to the caller.

## 5. Security and privacy

- Keep `.env`, API keys, tokens, database passwords, JWT signing secrets, SSH keys, service-account credentials, and other secrets out of commits, history, reports, logs, and screenshots.
- Keep `.env.example` placeholder-only: no real or reusable passwords, tokens, or signing secrets.
- Before every commit and push: inspect staged paths and content for secrets, inspect relevant Git history for accidental credentials, and verify ignore rules. Stop if a secret is detected; do not print its value.
- Do not commit `.venv`, `node_modules`, build outputs, local databases, private uploads, or other user data.
- Enforce authentication, RBAC, organization isolation, and resource authorization on every sensitive path; do not rely on frontend hiding as access control.
- Validate file content/type/size and prevent path traversal. Store private uploads outside public static directories.
- Log useful event context and request identifiers, not credentials, tokens, complete prompts, or sensitive document contents.

## 6. Validation and error handling

- Validate at boundaries: Pydantic for backend input/output contracts and TypeScript types for frontend API contracts.
- Return explicit, appropriate HTTP errors for invalid input, unauthenticated access, forbidden access, missing resources, conflicts, and dependency failures.
- Keep domain failures distinguishable from infrastructure failures; translate them to HTTP responses at the API boundary.
- Do not use broad exception catches, silent defaults, success-shaped fallbacks, or `as any`/unnecessary casts to hide defects.
- If fallback behavior is required, log a safe diagnostic and make the fallback state clear to the user or caller.
- Add focused tests for introduced behavior, especially tenant isolation, authorization, input validation, numerical correctness, and AI guards.
- Preserve useful loading, empty, and error states in the UI; do not replace failed data with fake dashboard metrics.

## 7. Documentation and delivery

- Update the relevant document when scope, architecture, rules, design tokens, or phase status changes.
- Keep [memory.md](./memory.md) factual and current; distinguish verified completion from planned work.
- Do not commit or push unless explicitly requested. Do not add co-authors or contributors unless explicitly authorized.
- Before claiming a phase is complete, run its relevant tests and verify its acceptance criteria.
