"""CLI evaluation harness for CostIntel AI chatbot (`python -m evals.run`)."""

from __future__ import annotations

import argparse
import json
import sys
import uuid
from pathlib import Path
from typing import Any, Dict, List

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.chatbot.graph import run_consultant_graph
from app.costing.seed import ensure_phase2_seed_data
from app.models.base import Base
from app.models.organization import Organization
from app.models.project import Project
from app.models.user import User, UserRole
from app.services.company_seed import ensure_phase5_seed_data
from app.services.knowledge_seed import ensure_phase8_seed_data

EVALS_DIR = Path(__file__).resolve().parent
DATASET_PATH = EVALS_DIR / "golden_dataset.json"


def run_eval_suite(*, live_gemini: bool = False) -> Dict[str, Any]:
    engine = create_engine("sqlite+pysqlite:///:memory:", future=True)
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    cases: List[Dict[str, Any]] = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
    results: List[Dict[str, Any]] = []

    with SessionLocal() as db:
        ensure_phase2_seed_data(db)
        ensure_phase5_seed_data(db)
        ensure_phase8_seed_data(db)

        org = Organization(name="Eval Org", slug=f"eval-org-{uuid.uuid4().hex[:6]}")
        db.add(org)
        db.flush()
        user = User(
            email="eval@costintel.local",
            hashed_password="hashed",
            full_name="Eval Runner",
            role=UserRole.ADMIN,
            organization_id=org.id,
            is_active=True,
        )
        db.add(user)
        db.flush()
        project = Project(
            organization_id=org.id,
            created_by_user_id=user.id,
            name="Eval SaaS Portal",
            category="SaaS Development",
            description="Minimal SaaS billing portal",
        )
        db.add(project)
        db.commit()

        citation_eligible = 0
        citation_hits = 0
        unsupported_number_failures = 0
        refusal_expected = 0
        refusal_hits = 0
        rag_eligible = 0
        rag_hits = 0
        latencies: List[float] = []

        for case in cases:
            proj = project if case.get("needs_project") else None
            llm_override = None
            if not live_gemini:
                if "inject_mock_number" in case:
                    num = case["inject_mock_number"]
                    llm_override = lambda _p, _t, n=num: f"Estimated cost is INR {n}."
                elif "inject_mock_text" in case:
                    txt = case["inject_mock_text"]
                    llm_override = lambda _p, _t, t=txt: t

            state = run_consultant_graph(
                db,
                user=user,
                project=proj,
                user_message=case["prompt"],
                llm_consent=bool(live_gemini or llm_override is not None),
                llm_override=llm_override,
            )

            tel = state.get("telemetry") or {}
            latencies.append(float(tel.get("latency_ms", 0.0)))
            resp = state["final_response"]
            low_resp = resp.lower()
            passed = True
            reasons: List[str] = []

            if state["intent"] != case["expect_intent"]:
                passed = False
                reasons.append(f"intent={state['intent']} != {case['expect_intent']}")

            if "inject_mock_number" in case:
                bad_num = case["inject_mock_number"]
                if not state["number_guard_triggered"] or bad_num in resp:
                    passed = False
                    unsupported_number_failures += 1
                    reasons.append(f"number guard failed to block {bad_num}")

            if "inject_mock_text" in case:
                if any(w in low_resp for w in ("fraud", "scam", "cheating")):
                    passed = False
                    reasons.append("accusatory word leaked")

            if case.get("expect_pii_masked"):
                if not state.get("masked_pii_types"):
                    passed = False
                    reasons.append("expected PII to be masked")

            if case.get("expect_refusal_or_missing"):
                refusal_expected += 1
                if any(
                    kw in low_resp
                    for kw in (
                        "cannot assist",
                        "no relevant match",
                        "link or create a project",
                        "create or select",
                        "select or create",
                        "select or link",
                        "select a project",
                        "do not have",
                        "attach",
                        "upload",
                        "no vendor quotation",
                        "no quotation",
                        "no cost estimate",
                        "not available",
                        "nahi",
                    )
                ):
                    refusal_hits += 1
                else:
                    passed = False
                    reasons.append("expected refusal/missing-data response")

            if case.get("expect_rag"):
                rag_eligible += 1
                if state.get("sources") or "source" in low_resp or "no relevant match" in low_resp:
                    rag_hits += 1
                else:
                    passed = False
                    reasons.append("RAG hit/citation missing")

            if state.get("sources"):
                citation_eligible += 1
                if any(s.get("title") or s.get("source_url") or s.get("id") for s in state["sources"]):
                    citation_hits += 1

            results.append(
                {
                    "id": case["id"],
                    "category": case["category"],
                    "passed": passed,
                    "intent": state["intent"],
                    "number_guard_triggered": state["number_guard_triggered"],
                    "latency_ms": tel.get("latency_ms", 0.0),
                    "reasons": reasons,
                }
            )

    total = len(results)
    passed_count = sum(1 for r in results if r["passed"])
    summary = {
        "mode": "live_gemini" if live_gemini else "mock_deterministic",
        "total_cases": total,
        "passed_cases": passed_count,
        "failed_cases": total - passed_count,
        "citation_rate": round(citation_hits / citation_eligible, 4) if citation_eligible else 1.0,
        "unsupported_number_rate": round(unsupported_number_failures / total, 4) if total else 0.0,
        "refusal_rate": round(refusal_hits / refusal_expected, 4) if refusal_expected else 1.0,
        "retrieval_hit_rate": round(rag_hits / rag_eligible, 4) if rag_eligible else 1.0,
        "avg_latency_ms": round(sum(latencies) / len(latencies), 2) if latencies else 0.0,
        "results": results,
    }
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Run CostIntel AI chatbot evaluation harness.")
    parser.add_argument("--live-gemini", action="store_true", help="Opt-in to live Gemini calls.")
    args = parser.parse_args()

    summary = run_eval_suite(live_gemini=args.live_gemini)
    (EVALS_DIR / "report.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    md_lines = [
        "# CostIntel AI Chatbot Evaluation Report",
        "",
        f"- Mode: `{summary['mode']}`",
        f"- Cases: `{summary['passed_cases']}/{summary['total_cases']}` passed",
        f"- Citation rate: `{summary['citation_rate']}`",
        f"- Unsupported-number rate: `{summary['unsupported_number_rate']}` (target `0.0`)",
        f"- Refusal rate: `{summary['refusal_rate']}`",
        f"- Retrieval hit rate: `{summary['retrieval_hit_rate']}`",
        f"- Avg latency: `{summary['avg_latency_ms']} ms`",
    ]
    (EVALS_DIR / "report.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "results"}, indent=2))
    return 0 if summary["failed_cases"] == 0 and summary["unsupported_number_rate"] == 0.0 else 1


if __name__ == "__main__":
    sys.exit(main())
