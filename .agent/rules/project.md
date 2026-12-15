# Project Rules
- Full spec: docs/PROJECT_SPEC.md. Har phase se pehle ise padho.
- Ek baar me sirf ek phase implement karo. Phase khatam hone par ruko aur report do.
- Cost numbers kabhi LLM se generate nahi hone chahiye. Sirf deterministic engine se.
- Koi bhi paid API / paid cloud service bina meri permission ke use mat karo. Free/local (Ollama, PostgreSQL in Docker) prefer karo.
- Fake data production me nahi. Demo data ko clearly "DEMO" label karo.
- Existing files overwrite mat karo. Pehle inspect karo.
- Har phase ke baad tests run karo aur README update karo.
- Stack: Next.js + TypeScript + Tailwind + shadcn/ui, FastAPI + SQLAlchemy + Alembic, PostgreSQL, Docker Compose.
