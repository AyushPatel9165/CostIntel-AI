import json
import logging
import re
from decimal import Decimal, InvalidOperation
from typing import List, Optional, Tuple

import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class ExtractedLineItem(BaseModel):
    title: str
    category: str = "development"
    amount: Decimal
    currency: str = "INR"
    is_recurring: bool = False
    notes: Optional[str] = None


class ExtractedQuotationData(BaseModel):
    """Structured quotation fields. Missing fields remain 'not found' or None."""

    model_config = ConfigDict(extra="ignore")

    vendor_name: str = "not found"
    quoted_amount: Optional[Decimal] = None
    currency: str = "not found"
    scope_summary: str = "not found"
    modules: List[str] = Field(default_factory=list)
    timeline_weeks: Optional[Decimal] = None
    timeline_text: str = "not found"
    team_composition: str = "not found"
    technology_stack: List[str] = Field(default_factory=list)
    infrastructure: str = "not found"
    maintenance_terms: str = "not found"
    payment_terms: str = "not found"
    exclusions: List[str] = Field(default_factory=list)
    warranty: str = "not found"
    support_terms: str = "not found"
    recurring_charges: Optional[Decimal] = None
    recurring_charges_note: str = "not found"
    line_items: List[ExtractedLineItem] = Field(default_factory=list)


def _find_line_value(text: str, prefixes: Tuple[str, ...]) -> Optional[str]:
    for line in text.splitlines():
        low = line.strip().lower()
        for pref in prefixes:
            if low.startswith(pref):
                parts = line.split(":", 1)
                if len(parts) == 2 and parts[1].strip():
                    return parts[1].strip()
    return None


def extract_quotation_rules_only(text: str) -> ExtractedQuotationData:
    """Deterministic regex/keyword extractor. Never guesses missing fields."""
    if not text or not text.strip():
        return ExtractedQuotationData()

    vendor = _find_line_value(text, ("vendor:", "company:", "from:", "prepared by:")) or "not found"

    currency = "not found"
    if re.search(r"\bINR\b|₹|Rs\.?", text, re.IGNORECASE):
        currency = "INR"
    elif re.search(r"\bUSD\b|\$", text, re.IGNORECASE):
        currency = "USD"
    elif re.search(r"\bGBP\b|£", text, re.IGNORECASE):
        currency = "GBP"
    elif re.search(r"\bEUR\b|€", text, re.IGNORECASE):
        currency = "EUR"

    quoted_amount: Optional[Decimal] = None
    amt_match = re.search(
        r"(?:total\s*(?:quoted\s*)?(?:amount|price|cost)|grand\s*total|quote\s*total)\s*[:\-]?\s*(?:INR|USD|GBP|EUR|Rs\.?|₹|\$|£|€)?\s*([0-9][0-9,]*(?:\.[0-9]{1,2})?)",
        text,
        re.IGNORECASE,
    )
    if amt_match:
        try:
            quoted_amount = Decimal(amt_match.group(1).replace(",", ""))
        except InvalidOperation:
            quoted_amount = None

    timeline_weeks: Optional[Decimal] = None
    timeline_text = _find_line_value(text, ("timeline:", "duration:", "delivery:")) or "not found"
    wk_match = re.search(r"(\d+(?:\.\d+)?)\s*weeks?", text, re.IGNORECASE)
    mo_match = re.search(r"(\d+(?:\.\d+)?)\s*months?", text, re.IGNORECASE)
    if wk_match:
        timeline_weeks = Decimal(wk_match.group(1))
        if timeline_text == "not found":
            timeline_text = wk_match.group(0)
    elif mo_match:
        timeline_weeks = (Decimal(mo_match.group(1)) * Decimal("4.33")).quantize(Decimal("0.01"))
        if timeline_text == "not found":
            timeline_text = mo_match.group(0)

    scope_summary = _find_line_value(text, ("scope:", "deliverables:", "summary:")) or (
        text.strip()[:500] if len(text.strip()) > 30 else "not found"
    )
    team = _find_line_value(text, ("team:", "team composition:", "resources:")) or "not found"
    infra = _find_line_value(text, ("infrastructure:", "hosting:", "cloud:")) or "not found"
    maint = _find_line_value(text, ("maintenance:", "amc:")) or "not found"
    payment = _find_line_value(text, ("payment:", "payment terms:")) or "not found"
    warranty = _find_line_value(text, ("warranty:",)) or "not found"
    support = _find_line_value(text, ("support:", "sla:")) or "not found"
    excl_line = _find_line_value(text, ("exclusions:", "excluded:"))
    exclusions = [s.strip() for s in excl_line.split(",") if s.strip()] if excl_line else []

    techs = [
        t
        for t in ("Python", "FastAPI", "Next.js", "React", "TypeScript", "PostgreSQL", "Docker", "AWS", "LangGraph")
        if re.search(rf"\b{re.escape(t)}\b", text, re.IGNORECASE)
    ]

    mod_line = _find_line_value(text, ("modules:", "features:"))
    modules = [s.strip() for s in mod_line.split(",") if s.strip()] if mod_line else []

    recurring_charges: Optional[Decimal] = None
    recurring_note = _find_line_value(text, ("recurring:", "monthly:", "subscription:")) or "not found"
    rec_match = re.search(
        r"(?:monthly|recurring|subscription)\s*(?:fee|charge|cost)?\s*[:\-]?\s*(?:INR|USD|Rs\.?|₹|\$)?\s*([0-9][0-9,]*(?:\.[0-9]{1,2})?)",
        text,
        re.IGNORECASE,
    )
    if rec_match:
        try:
            recurring_charges = Decimal(rec_match.group(1).replace(",", ""))
        except InvalidOperation:
            recurring_charges = None

    return ExtractedQuotationData(
        vendor_name=vendor,
        quoted_amount=quoted_amount,
        currency=currency,
        scope_summary=scope_summary,
        modules=modules,
        timeline_weeks=timeline_weeks,
        timeline_text=timeline_text,
        team_composition=team,
        technology_stack=techs,
        infrastructure=infra,
        maintenance_terms=maint,
        payment_terms=payment,
        exclusions=exclusions,
        warranty=warranty,
        support_terms=support,
        recurring_charges=recurring_charges,
        recurring_charges_note=recurring_note,
    )


def extract_quotation_fields(
    *,
    text: str,
    use_llm: bool = False,
    llm_consent: bool = False,
) -> Tuple[ExtractedQuotationData, str]:
    """Extract quotation fields. Requires explicit user consent before sending text to Gemini."""
    settings = get_settings()
    if not (use_llm and llm_consent and settings.GEMINI_API_KEY.strip() and text.strip()):
        return extract_quotation_rules_only(text), "rules_only"

    system_prompt = (
        "Extract structured fields from this vendor quotation text into JSON. "
        "If any field is not explicitly present, set string fields to 'not found' and numeric fields to null. "
        "Never guess or invent numbers."
    )
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{settings.GEMINI_MODEL}:generateContent"
    )
    payload = {
        "system_instruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": text[:12000]}]}],
        "generationConfig": {"temperature": 0.0, "responseMimeType": "application/json"},
    }
    headers = {"Content-Type": "application/json", "x-goog-api-key": settings.GEMINI_API_KEY.strip()}

    try:
        with httpx.Client(timeout=20.0) as client:
            resp = client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
            raw = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
            return ExtractedQuotationData.model_validate_json(raw), "gemini"
    except (ValidationError, json.JSONDecodeError, KeyError, IndexError, httpx.HTTPError, ValueError) as exc:
        logger.warning("Gemini quotation extraction failed (%s), falling back to rules_only", type(exc).__name__)
        return extract_quotation_rules_only(text), "rules_only"
