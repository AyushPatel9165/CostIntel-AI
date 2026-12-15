# Project Rules

- Product specification: `docs/PROJECT_SPEC.md`; concise product brief: `docs/prd.md`.
- Read `docs/Rules.md`, `docs/architecture.md`, and `docs/phases.md` before relevant changes.
- Implement one approved phase at a time. At phase end, test, update docs, and report completed and pending work.
- Never let an LLM create cost figures; use deterministic costing and traceable data.
- Never expose secrets, private uploads, or tenant data. Scan staged files and relevant Git history before any commit/push; stop on secret findings.
- Do not activate paid APIs or cloud services without explicit permission.
- Do not present demo, unverified, or unavailable data as verified or factual.
- Inspect the worktree before editing. Preserve existing changes; do not overwrite working files blindly.
- Keep to the existing stack unless a justified change is approved: Next.js/TypeScript/Tailwind, FastAPI/Pydantic/SQLAlchemy/Alembic, PostgreSQL, Docker Compose.
- Keep `docs/memory.md` factual and update it when verified project status or active work changes.
