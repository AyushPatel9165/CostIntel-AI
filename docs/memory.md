# CostIntel AI — Project Memory

**Last updated:** 2026-12-15  
**Purpose:** Short handoff note. Detailed requirements belong in [prd.md](./prd.md); phase history belongs in [phases.md](./phases.md).

## Project status

Per the current [README.md](../README.md), Phases 1–8, 10, and 11 are reported complete. Phase 9 ML training/prediction is deferred until suitable validated historical data exists. Re-check tests and implementation before repeating these status claims.

## Current documentation work

This task adds or updates:

- [prd.md](./prd.md) — product, users, journeys, requirements, and acceptance measures.
- [architecture.md](./architecture.md) — runtime flow, components, boundaries, and stack.
- [Rules.md](./Rules.md) — engineering, security, error-handling, and AI constraints.
- [phases.md](./phases.md) — delivery scope, status, and phase gates.
- [design.md](./design.md) — current visual tokens and UI guidance.
- [memory.md](./memory.md) — this handoff.

## Worktree cautions

At the start of this documentation task, the worktree already contained unrelated uncommitted changes across the README, environment template, backend, frontend, Docker configuration, and tests. They were not created or reviewed as part of this documentation task. Before modifying or staging anything else, inspect `git status --short` and the relevant diffs; preserve existing work.

The current commit `964231e` is local and unpushed. Its configuration defaults require a security review before any push. Never push until `.env.example` contains placeholders only, staged content and relevant Git history have been scanned for secrets, and ignore rules have been checked. Do not print secret values.

## Working agreement

- Keep `.env`, credentials, virtual environments, dependency folders, generated build outputs, and private uploads out of Git.
- Do not commit or push without explicit authorization.
- Cost arithmetic stays deterministic; ML stays deferred until data is validated.
- Update this file only when verified project status or the active work item changes; keep it factual and concise.
