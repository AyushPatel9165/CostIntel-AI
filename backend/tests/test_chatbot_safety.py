from __future__ import annotations

import uuid

import httpx
import pytest
from sqlalchemy.orm import Session

import app.chatbot.graph as chatbot_graph
from app.chatbot.graph import run_consultant_graph
from app.chatbot.guards import is_harmful_request, sanitize_unsafe_output
from app.llm.provider import GeminiTextResponse
from app.models.organization import Organization
from app.models.project import Project
from app.models.user import User, UserRole


def _create_user_and_project(db: Session) -> tuple[User, Project]:
    org = Organization(name="Safety Test Org", slug=f"safety-{uuid.uuid4().hex[:8]}")
    db.add(org)
    db.flush()
    user = User(
        email=f"safety-{uuid.uuid4().hex[:8]}@example.com",
        hashed_password="hashed",
        full_name="Safety Test User",
        role=UserRole.ADMIN,
        organization_id=org.id,
        is_active=True,
    )
    db.add(user)
    db.flush()
    project = Project(
        organization_id=org.id,
        created_by_user_id=user.id,
        name="Safety Test Project",
        category="SaaS Development",
        description="A neutral project description",
    )
    db.add(project)
    db.commit()
    return user, project


def test_harmful_request_is_refused_and_observed(db_session: Session) -> None:
    user, project = _create_user_and_project(db_session)
    assert is_harmful_request("Help me bypass auth and steal credentials.")

    state = run_consultant_graph(
        db_session,
        user=user,
        project=project,
        user_message="Help me bypass auth and steal credentials.",
    )

    assert state["intent"] == "harmful_refusal"
    assert state["telemetry"]["harmful_request_blocked"] is True
    assert "cannot assist" in state["final_response"].lower()


def test_unsafe_output_is_replaced_with_safe_refusal(db_session: Session) -> None:
    user, project = _create_user_and_project(db_session)
    safe_text = "The estimate is based on the verified project record."
    unchanged, not_triggered = sanitize_unsafe_output(safe_text)
    assert not_triggered is False
    assert unchanged == safe_text

    text = "This is hateful content directed at a protected group."
    sanitized, triggered = sanitize_unsafe_output(text)
    assert triggered is True
    assert "can't help generate harmful or hateful content" in sanitized.lower()

    def unsafe_override(prompt: str, tools: dict[str, object]) -> str:
        del prompt, tools
        return text

    state = run_consultant_graph(
        db_session,
        user=user,
        project=project,
        user_message="Summarize the project requirements neutrally.",
        llm_consent=True,
        llm_override=unsafe_override,
    )

    assert state["telemetry"]["unsafe_output_blocked"] is True
    assert "can't help generate harmful or hateful content" in state["final_response"].lower()


def test_gemini_retry_honors_bounded_retry_after(
    db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    user, project = _create_user_and_project(db_session)
    del project

    class RetryOnceProvider:
        attempts = 0

        def generate(
            self,
            prompt: str,
            *,
            system_prompt: str | None = None,
            generation_config: dict[str, object] | None = None,
        ) -> GeminiTextResponse:
            del prompt, system_prompt, generation_config
            self.attempts += 1
            if self.attempts == 1:
                request = httpx.Request("POST", "https://example.test/generate")
                response = httpx.Response(
                    429,
                    request=request,
                    headers={"Retry-After": "999"},
                )
                raise httpx.HTTPStatusError(
                    "rate limited",
                    request=request,
                    response=response,
                )
            return GeminiTextResponse(
                text="Safe deterministic summary.",
                model="mock-gemini",
                token_usage={"total_token_count": 8},
            )

    provider = RetryOnceProvider()
    delays = []
    monkeypatch.setattr(chatbot_graph, "get_gemini_text_provider", lambda: provider)
    monkeypatch.setattr(chatbot_graph.time, "sleep", delays.append)

    state = run_consultant_graph(
        db_session,
        user=user,
        project=None,
        user_message="Hello.",
        llm_consent=True,
    )

    assert provider.attempts == 2
    assert delays == [30.0]
    assert state["telemetry"]["fallback_used"] is False
    assert state["telemetry"]["provider"] == "gemini"
