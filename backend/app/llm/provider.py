import json
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

import httpx
from pydantic import ValidationError

from app.core.config import get_settings
from app.llm.schemas import StructuredRequirementOutput

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You are an expert IT Systems Analyst. Extract structured technical requirements from the "
    "client's project description into valid JSON matching the exact schema. "
    "CRITICAL RULES: "
    "1) NEVER include costs, prices, hourly rates, budgets, or hour estimates. "
    "2) If a field (security_level, data_volume, deployment_type, availability_tier, scalability, "
    "performance_requirements, maintenance_requirements, complexity_level) is not clearly stated, "
    "set it to 'unknown', add its name to missing_fields, and add a clear follow-up question in "
    "follow_up_questions. "
    "3) Output ONLY JSON with keys: category, business_objective, functional_requirements, "
    "non_functional_requirements, modules, user_roles, integrations, data_volume, security_level, "
    "performance_requirements, scalability, availability_tier, deployment_type, "
    "maintenance_requirements, complexity_level, missing_fields, follow_up_questions."
)


class LLMProvider(ABC):
    """Provider abstraction for requirement extraction (no pricing/cost generation)."""

    name: str

    @abstractmethod
    def analyze_requirements(
        self, description: str, answers: Optional[Dict[str, str]] = None
    ) -> StructuredRequirementOutput:
        raise NotImplementedError


def _merge_answers_text(description: str, answers: Optional[Dict[str, str]]) -> str:
    if not answers:
        return description
    extra = "\n".join(f"- {k}: {v}" for k, v in answers.items() if v and v.strip())
    return f"{description}\n\nClarifications provided by client:\n{extra}" if extra else description


class RulesOnlyProvider(LLMProvider):
    """Deterministic keyword/rule-based analyzer requiring zero external LLM."""

    name = "rules_only"

    def analyze_requirements(
        self, description: str, answers: Optional[Dict[str, str]] = None
    ) -> StructuredRequirementOutput:
        combined = _merge_answers_text(description, answers)
        text = combined.lower()

        if any(k in text for k in ("rag", "retrieval", "knowledge base")):
            category = "RAG Systems"
        elif any(k in text for k in ("agent", "multi-agent", "langgraph")):
            category = "AI Agents"
        elif any(k in text for k in ("ai", "llm", "chatbot", "machine learning", "ml", "automation")):
            category = "AI/ML Development"
        elif any(k in text for k in ("etl", "warehouse", "data pipeline", "analytics", "bi")):
            category = "Data Warehousing"
        elif any(k in text for k in ("saas", "multi-tenant")):
            category = "SaaS Development"
        elif any(k in text for k in ("mobile", "android", "ios", "flutter")):
            category = "Mobile Application Development"
        elif any(k in text for k in ("cloud", "kubernetes", "aws", "azure", "gcp", "devops")):
            category = "Cloud Migration"
        elif any(k in text for k in ("security", "pentest", "soc2", "audit")):
            category = "Cybersecurity"
        elif any(k in text for k in ("web", "portal", "dashboard", "ecommerce", "e-commerce")):
            category = "Web Application Development"
        else:
            category = "Custom Software Development"

        modules: List[str] = []
        module_keywords = [
            ("Authentication & RBAC", ("auth", "login", "rbac", "role", "sso")),
            ("Admin Console", ("admin", "backoffice", "management")),
            ("Analytics Dashboard", ("dashboard", "analytics", "report", "chart")),
            ("RAG & Vector Search", ("rag", "vector", "embedding", "knowledge")),
            ("AI Workflow / Agent Orchestration", ("agent", "workflow", "automation", "chatbot")),
            ("Payment & Billing", ("payment", "stripe", "razorpay", "billing", "invoice")),
            ("Notification Service", ("email", "sms", "whatsapp", "notification")),
        ]
        for label, kws in module_keywords:
            if any(kw in text for kw in kws):
                modules.append(label)
        if not modules:
            modules.append("Core Application Module")

        integrations: List[str] = []
        for int_name, kws in [
            ("CRM", ("crm", "salesforce", "hubspot", "zoho")),
            ("Payment Gateway", ("razorpay", "stripe", "payment")),
            ("ERP", ("erp", "sap", "tally")),
            ("Slack / Teams", ("slack", "teams")),
            ("Email / WhatsApp", ("whatsapp", "sendgrid", "smtp")),
        ]:
            if any(kw in text for kw in kws):
                integrations.append(int_name)

        user_roles: List[str] = []
        for role_name, kws in [
            ("End User / Customer", ("customer", "client", "user", "patient", "buyer")),
            ("Administrator", ("admin", "administrator", "manager")),
            ("Analyst / Operator", ("analyst", "support", "agent", "staff")),
        ]:
            if any(kw in text for kw in kws):
                user_roles.append(role_name)
        if not user_roles:
            user_roles.append("Standard User")

        security_level = "unknown"
        if any(k in text for k in ("hipaa", "soc2", "iso27001", "pci", "regulated", "gdpr")):
            security_level = "regulated"
        elif any(k in text for k in ("encryption", "2fa", "mfa", "sso", "audit log", "enhanced")):
            security_level = "enhanced"
        elif any(k in text for k in ("standard security", "basic auth", "jwt", "https")):
            security_level = "standard"

        data_volume = "unknown"
        if any(k in text for k in ("terabyte", "million", "high volume", "big data", "enterprise data")):
            data_volume = "high"
        elif any(k in text for k in ("moderate", "medium", "thousands")):
            data_volume = "medium"
        elif any(k in text for k in ("small", "low volume", "mvp")):
            data_volume = "low"

        deployment_type = "unknown"
        if any(k in text for k in ("on-prem", "on premise", "self-hosted", "private")):
            deployment_type = "on-premise"
        elif any(k in text for k in ("aws", "azure", "gcp", "cloud", "docker", "kubernetes")):
            deployment_type = "cloud"

        availability_tier = "unknown"
        if any(k in text for k in ("99.99", "high availability", "multi-region", "ha")):
            availability_tier = "high-availability"
        elif any(k in text for k in ("99.9", "standard uptime")):
            availability_tier = "standard"

        complexity_level = "unknown"
        if any(k in text for k in ("enterprise", "multi-region", "multi-agent", "compliance")):
            complexity_level = "enterprise"
        elif len(modules) >= 4 or len(integrations) >= 3 or "ai" in category.lower():
            complexity_level = "high"
        elif len(modules) >= 2:
            complexity_level = "medium"

        missing_fields: List[str] = []
        follow_up_questions: List[str] = []
        if security_level == "unknown":
            missing_fields.append("security_level")
            follow_up_questions.append(
                "What security or compliance standards are required (standard, enhanced, or regulated like SOC2/HIPAA)?"
            )
        if data_volume == "unknown":
            missing_fields.append("data_volume")
            follow_up_questions.append(
                "What is the expected user count, transaction volume, or data size (low, medium, high, enterprise)?"
            )
        if deployment_type == "unknown":
            missing_fields.append("deployment_type")
            follow_up_questions.append(
                "Where should the system be deployed (cloud AWS/Azure/GCP, on-premise, or hybrid)?"
            )
        if availability_tier == "unknown":
            missing_fields.append("availability_tier")
            follow_up_questions.append(
                "What uptime/availability SLA do you need (standard business hours vs 99.9%+ HA)?"
            )
        if not integrations:
            missing_fields.append("integrations")
            follow_up_questions.append(
                "Which existing systems or third-party APIs (CRM, ERP, payment gateways, SSO) need integration?"
            )

        return StructuredRequirementOutput(
            category=category,
            business_objective=description.strip()[:1000] or "Not specified",
            functional_requirements=[f"Implement {m}" for m in modules],
            non_functional_requirements=[
                f"Security: {security_level}",
                f"Deployment: {deployment_type}",
            ],
            modules=modules,
            user_roles=user_roles,
            integrations=integrations,
            data_volume=data_volume,  # type: ignore[arg-type]
            security_level=security_level,  # type: ignore[arg-type]
            performance_requirements="unknown",
            scalability="unknown",
            availability_tier=availability_tier,
            deployment_type=deployment_type,
            maintenance_requirements="unknown",
            complexity_level=complexity_level,  # type: ignore[arg-type]
            missing_fields=missing_fields,
            follow_up_questions=follow_up_questions,
        )


@dataclass(frozen=True)
class GeminiTextResponse:
    text: str
    model: str
    token_usage: Dict[str, int]


class GeminiTextProvider:
    """Shared Gemini transport; credentials are sent only in the API-key header."""

    def __init__(
        self,
        *,
        api_key: str,
        model: str,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._api_key = api_key
        self._model = model.strip().removeprefix("models/")
        self._transport = transport

    def generate(
        self,
        prompt: str,
        *,
        system_prompt: Optional[str] = None,
        generation_config: Optional[Dict[str, Any]] = None,
    ) -> GeminiTextResponse:
        if not self._api_key:
            raise RuntimeError("GEMINI_API_KEY is not configured")
        payload: Dict[str, Any] = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        }
        if system_prompt:
            payload["system_instruction"] = {"parts": [{"text": system_prompt}]}
        if generation_config:
            payload["generationConfig"] = generation_config

        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self._model}:generateContent"
        )
        with httpx.Client(timeout=20.0, transport=self._transport) as client:
            response = client.post(
                url,
                json=payload,
                headers={
                    "Content-Type": "application/json",
                    "x-goog-api-key": self._api_key,
                },
            )
            response.raise_for_status()
            body = response.json()

        if not isinstance(body, dict):
            raise ValueError("Invalid Gemini response shape")
        candidates = body.get("candidates")
        if not isinstance(candidates, list) or not candidates or not isinstance(candidates[0], dict):
            raise ValueError("Gemini response has no candidate")
        content = candidates[0].get("content")
        parts = content.get("parts") if isinstance(content, dict) else None
        if not isinstance(parts, list) or not parts or not isinstance(parts[0], dict):
            raise ValueError("Gemini response has no text part")
        text = parts[0].get("text")
        if not isinstance(text, str):
            raise ValueError("Gemini response text is invalid")

        token_usage: Dict[str, int] = {}
        usage_metadata = body.get("usageMetadata") or {}
        if isinstance(usage_metadata, dict):
            for source_key, key in (
                ("promptTokenCount", "prompt_token_count"),
                ("candidatesTokenCount", "candidates_token_count"),
                ("totalTokenCount", "total_token_count"),
            ):
                value = usage_metadata.get(source_key)
                if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
                    token_usage[key] = value
        return GeminiTextResponse(text=text, model=self._model, token_usage=token_usage)


def get_gemini_text_provider(preferred: Optional[str] = None) -> Optional[GeminiTextProvider]:
    """Resolve Gemini only when explicitly selected and configured from backend settings."""
    settings = get_settings()
    choice = (preferred or settings.LLM_PROVIDER or "rules_only").strip().lower()
    if choice != "gemini" or not settings.GEMINI_API_KEY.strip():
        return None
    return GeminiTextProvider(
        api_key=settings.GEMINI_API_KEY.strip(),
        model=settings.GEMINI_MODEL,
    )


class GeminiProvider(LLMProvider):
    """Google Gemini free-tier REST provider (API key sent via header, never logged)."""

    name = "gemini"

    def __init__(self, api_key: str, model: str = "gemini-3.5-flash-lite") -> None:
        self._api_key = api_key
        self._model = model.strip().removeprefix("models/")

    def analyze_requirements(
        self, description: str, answers: Optional[Dict[str, str]] = None
    ) -> StructuredRequirementOutput:
        if not self._api_key:
            raise RuntimeError("GEMINI_API_KEY is not configured")

        prompt = _merge_answers_text(description, answers)
        response = GeminiTextProvider(api_key=self._api_key, model=self._model).generate(
            prompt,
            system_prompt=SYSTEM_PROMPT,
            generation_config={
                "temperature": 0.1,
                "responseMimeType": "application/json",
            },
        )
        return StructuredRequirementOutput.model_validate_json(response.text)


class OllamaProvider(LLMProvider):
    """Local Ollama provider (zero paid API cost)."""

    name = "ollama"

    def __init__(self, base_url: str = "http://localhost:11434", model: str = "llama3.1") -> None:
        self._base_url = base_url.rstrip("/")
        self._model = model

    def analyze_requirements(
        self, description: str, answers: Optional[Dict[str, str]] = None
    ) -> StructuredRequirementOutput:
        prompt = _merge_answers_text(description, answers)
        url = f"{self._base_url}/api/chat"
        payload = {
            "model": self._model,
            "stream": False,
            "format": "json",
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
        }
        with httpx.Client(timeout=30.0) as client:
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            data = resp.json()

        raw_text = data["message"]["content"]
        return StructuredRequirementOutput.model_validate_json(raw_text)


def get_llm_provider(preferred: Optional[str] = None) -> LLMProvider:
    """Resolve provider: explicit preference -> rules_only default (Gemini only when explicitly set)."""
    settings = get_settings()
    choice = (preferred or settings.LLM_PROVIDER or "rules_only").strip().lower()

    if choice == "ollama":
        return OllamaProvider(base_url=settings.OLLAMA_BASE_URL, model=settings.OLLAMA_MODEL)
    if choice == "gemini":
        if settings.GEMINI_API_KEY.strip():
            return GeminiProvider(api_key=settings.GEMINI_API_KEY.strip(), model=settings.GEMINI_MODEL)
        return RulesOnlyProvider()
    return RulesOnlyProvider()


def analyze_with_fallback(
    *,
    description: str,
    answers: Optional[Dict[str, str]] = None,
    provider: Optional[LLMProvider] = None,
) -> Tuple[StructuredRequirementOutput, str]:
    """Run requirement extraction with 1 retry on invalid output, then RULES_ONLY fallback."""
    active_provider = provider or get_llm_provider()
    if active_provider.name == "rules_only":
        return active_provider.analyze_requirements(description, answers), "rules_only"

    for attempt in range(2):
        try:
            result = active_provider.analyze_requirements(description, answers)
            return result, active_provider.name
        except (ValidationError, json.JSONDecodeError, KeyError, IndexError, httpx.HTTPError, ValueError) as exc:
            logger.warning(
                "Requirement analysis attempt %d failed for provider %s: %s",
                attempt + 1,
                active_provider.name,
                type(exc).__name__,
            )

    fallback = RulesOnlyProvider()
    return fallback.analyze_requirements(description, answers), "rules_only"
