import ast
import json
from pathlib import Path
from typing import Dict, Optional

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.costing.seed import ensure_phase2_seed_data
from app.llm.provider import GeminiProvider, LLMProvider, RulesOnlyProvider, analyze_with_fallback
from app.llm.schemas import StructuredRequirementOutput


def _register(client: TestClient, email: str, org_name: str) -> dict:
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword123!",
            "full_name": "Owner",
            "organization_name": org_name,
            "country": "India",
            "city": "Bengaluru",
        },
    )
    assert res.status_code == 201
    return res.json()


def test_schema_validation_forbids_cost_fields() -> None:
    with pytest.raises(ValidationError):
        StructuredRequirementOutput.model_validate(
            {
                "category": "Web Application Development",
                "business_objective": "Build portal",
                "estimated_cost": 500000,
            }
        )


def test_invalid_llm_output_falls_back_to_rules_only() -> None:
    class BrokenLLMProvider(LLMProvider):
        name = "gemini"
        calls = 0

        def analyze_requirements(
            self, description: str, answers: Optional[Dict[str, str]] = None
        ) -> StructuredRequirementOutput:
            self.calls += 1
            raise ValueError("Invalid JSON from LLM")

    broken = BrokenLLMProvider()
    result, used_provider = analyze_with_fallback(
        description="Build an AI chatbot with RAG and CRM integration",
        provider=broken,
    )
    assert broken.calls == 2  # retried once before fallback
    assert used_provider == "rules_only"
    assert result.category in {"RAG Systems", "AI/ML Development"}


def test_mocked_gemini_provider_no_real_api_call(monkeypatch: pytest.MonkeyPatch) -> None:
    captured_headers: dict = {}

    class FakeResponse:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            payload = {
                "category": "RAG Systems",
                "business_objective": "Enterprise document QA",
                "functional_requirements": ["PDF ingestion", "Semantic search"],
                "non_functional_requirements": ["Audit logging"],
                "modules": ["RAG Pipeline", "Admin Console"],
                "user_roles": ["Analyst", "Admin"],
                "integrations": ["SSO"],
                "data_volume": "medium",
                "security_level": "enhanced",
                "performance_requirements": "unknown",
                "scalability": "unknown",
                "availability_tier": "standard",
                "deployment_type": "cloud",
                "maintenance_requirements": "unknown",
                "complexity_level": "high",
                "missing_fields": ["performance_requirements", "scalability"],
                "follow_up_questions": ["What concurrent user load is expected?"],
            }
            return {
                "candidates": [{"content": {"parts": [{"text": json.dumps(payload)}]}}]
            }

    class FakeClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args) -> None:
            return None

        def post(self, url: str, json: dict, headers: dict) -> FakeResponse:
            assert "key=" not in url  # API key must never be in URL
            captured_headers.update(headers)
            return FakeResponse()

    monkeypatch.setattr("app.llm.provider.httpx.Client", FakeClient)
    provider = GeminiProvider(api_key="fake-test-key")
    out, used = analyze_with_fallback(description="Build enterprise RAG", provider=provider)
    assert used == "gemini"
    assert captured_headers["x-goog-api-key"] == "fake-test-key"
    assert out.category == "RAG Systems"
    assert "RAG Pipeline" in out.modules


def test_rules_only_marks_unknowns_and_generates_follow_ups() -> None:
    provider = RulesOnlyProvider()
    out = provider.analyze_requirements("I want to build a web portal for my business.")
    assert out.security_level == "unknown"
    assert out.data_volume == "unknown"
    assert "security_level" in out.missing_fields
    assert len(out.follow_up_questions) >= 3


def test_requirements_scope_api_and_org_isolation(
    client: TestClient, db_session: Session
) -> None:
    ensure_phase2_seed_data(db_session)
    org_a = _register(client, "req_a@orga.in", "Req Org A")
    org_b = _register(client, "req_b@orgb.in", "Req Org B")
    headers_a = {"Authorization": f"Bearer {org_a['access_token']}"}
    headers_b = {"Authorization": f"Bearer {org_b['access_token']}"}

    proj = client.post(
        "/api/v1/projects",
        headers=headers_a,
        json={"name": "AI Support Platform", "target_country": "India", "target_city": "Bengaluru"},
    ).json()
    pid = proj["id"]

    # Analyze using rules_only
    analyze_res = client.post(
        f"/api/v1/projects/{pid}/analyze",
        headers=headers_a,
        json={
            "description": "Need a RAG chatbot with admin dashboard and CRM integration.",
            "provider": "rules_only",
        },
    )
    assert analyze_res.status_code == 200
    req_data = analyze_res.json()
    assert req_data["analyzer_provider"] == "rules_only"
    assert "privacy_notice" in req_data

    # Update requirements
    upd_res = client.put(
        f"/api/v1/projects/{pid}/requirements",
        headers=headers_a,
        json={"security_level": "enhanced", "complexity_level": "high"},
    )
    assert upd_res.status_code == 200
    assert upd_res.json()["security_level"] == "enhanced"

    # Generate deterministic WBS scope
    scope_res = client.post(
        f"/api/v1/projects/{pid}/scope",
        headers=headers_a,
        json={"regenerate_from_requirements": True},
    )
    assert scope_res.status_code == 200
    scope = scope_res.json()
    assert scope["hours_source"] == "deterministic_wbs_engine"
    assert len(scope["tasks"]) >= 5

    # Org B cannot access Org A's requirements or scope
    assert client.get(f"/api/v1/projects/{pid}/requirements", headers=headers_b).status_code == 404
    assert client.get(f"/api/v1/projects/{pid}/scope", headers=headers_b).status_code == 404
    assert (
        client.post(
            f"/api/v1/projects/{pid}/analyze",
            headers=headers_b,
            json={"description": "Intrusion test"},
        ).status_code
        == 404
    )


def test_llm_module_does_not_inject_numbers_into_cost_engine() -> None:
    llm_dir = Path(__file__).resolve().parent.parent / "app" / "llm"
    for py_file in llm_dir.glob("*.py"):
        tree = ast.parse(py_file.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert "costing" not in alias.name, f"llm/ must not import {alias.name}"
            elif isinstance(node, ast.ImportFrom) and node.module:
                assert "costing" not in node.module, f"llm/ must not import {node.module}"

    forbidden_fields = {"cost", "price", "hourly_rate", "rate", "hours", "estimated_hours", "budget"}
    schema_fields = set(StructuredRequirementOutput.model_fields.keys())
    assert schema_fields.isdisjoint(forbidden_fields)


def test_get_llm_provider_defaults_to_rules_only_unless_gemini_explicit(monkeypatch) -> None:
    from app.core.config import get_settings
    from app.llm.provider import get_llm_provider

    settings = get_settings()
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "fake-test-key")
    monkeypatch.setattr(settings, "LLM_PROVIDER", "rules_only")
    assert isinstance(get_llm_provider(), RulesOnlyProvider)

    monkeypatch.setattr(settings, "LLM_PROVIDER", "")
    assert isinstance(get_llm_provider(), RulesOnlyProvider)

    monkeypatch.setattr(settings, "LLM_PROVIDER", "gemini")
    assert isinstance(get_llm_provider(), GeminiProvider)

