from decimal import Decimal, ROUND_HALF_UP
from statistics import mean, stdev
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.costing import CostEstimate
from app.models.pricing_data import ExchangeRate
from app.models.quotation import Quotation, RiskFinding


class CurrencyMismatchError(ValueError):
    """Raised when quote and estimate currencies differ and no timestamped FX rate exists."""


def _q2(v: Decimal) -> Decimal:
    return v.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _resolve_fx_rate(
    db: Session,
    *,
    from_currency: str,
    to_currency: str,
) -> Optional[Tuple[Decimal, str]]:
    fc = from_currency.upper()
    tc = to_currency.upper()
    if fc == tc:
        return Decimal("1.0000"), "same_currency"

    direct = db.scalar(
        select(ExchangeRate)
        .where(ExchangeRate.base_currency == fc, ExchangeRate.target_currency == tc)
        .order_by(ExchangeRate.rate_timestamp.desc())
        .limit(1)
    )
    if direct is not None:
        return Decimal(str(direct.rate)), direct.rate_timestamp.isoformat()

    inverse = db.scalar(
        select(ExchangeRate)
        .where(ExchangeRate.base_currency == tc, ExchangeRate.target_currency == fc)
        .order_by(ExchangeRate.rate_timestamp.desc())
        .limit(1)
    )
    if inverse is not None and Decimal(str(inverse.rate)) > 0:
        inv_rate = (Decimal("1") / Decimal(str(inverse.rate))).quantize(Decimal("0.00000001"))
        return inv_rate, inverse.rate_timestamp.isoformat()

    return None


def compare_quotation_against_estimate(
    db: Session,
    *,
    quotation: Quotation,
    estimate: CostEstimate,
) -> Dict[str, Any]:
    """Deterministically compare a vendor quotation against the independent cost estimate.

    Always uses neutral, evidence-backed language (never accuses a vendor of fraud/scam).
    """
    est_curr = estimate.currency.upper()
    q_curr = (quotation.currency or "not found").upper()

    converted_amount: Optional[Decimal] = None
    fx_info: Optional[Dict[str, Any]] = None

    if quotation.quoted_amount is not None:
        if q_curr == "NOT FOUND":
            raise CurrencyMismatchError(
                "Quotation currency is 'not found'. Please set the currency before comparing."
            )
        if q_curr != est_curr:
            fx = _resolve_fx_rate(db, from_currency=q_curr, to_currency=est_curr)
            if fx is None:
                raise CurrencyMismatchError(
                    f"Cannot compare quotation in {q_curr} against estimate in {est_curr} "
                    f"without a timestamped exchange rate in exchange_rates."
                )
            rate_val, ts = fx
            converted_amount = _q2(Decimal(str(quotation.quoted_amount)) * rate_val)
            fx_info = {
                "from_currency": q_curr,
                "to_currency": est_curr,
                "rate": float(rate_val),
                "rate_timestamp": ts,
            }
        else:
            converted_amount = _q2(Decimal(str(quotation.quoted_amount)))

    min_cost = Decimal(str(estimate.scenarios["minimum"]["total_project_cost"]))
    exp_cost = Decimal(str(estimate.scenarios["expected"]["total_project_cost"]))
    prem_cost = Decimal(str(estimate.scenarios["premium"]["total_project_cost"]))
    exp_weeks = Decimal(str(estimate.scenarios["expected"]["timeline_weeks"]))

    findings_specs: List[Dict[str, Any]] = []

    # 1. Price variance checks
    variance_pct: Optional[float] = None
    if converted_amount is not None and exp_cost > 0:
        variance_pct = float(_q2(((converted_amount - exp_cost) / exp_cost) * Decimal("100")))
        if converted_amount > exp_cost * Decimal("1.25"):
            findings_specs.append(
                {
                    "finding_type": "potential_overpricing",
                    "severity": "high" if converted_amount > prem_cost else "medium",
                    "confidence": "high",
                    "title": f"Quoted amount is {variance_pct}% above expected benchmark",
                    "explanation": (
                        f"The quoted amount ({est_curr} {converted_amount:,.2f}) is {variance_pct}% "
                        f"above the independent expected estimate ({est_curr} {exp_cost:,.2f}). "
                        f"This is an item to verify with the vendor regarding scope, team seniority, or SLA inclusions."
                    ),
                    "evidence": {
                        "quoted_amount_normalized": float(converted_amount),
                        "expected_estimate": float(exp_cost),
                        "premium_estimate": float(prem_cost),
                        "variance_pct": variance_pct,
                    },
                    "suggested_question": (
                        "Which specific deliverables, enterprise SLAs, or senior roles account for "
                        "the difference above the fair-market baseline?"
                    ),
                }
            )
        elif converted_amount < min_cost * Decimal("0.85"):
            below_pct = float(_q2(((min_cost - converted_amount) / min_cost) * Decimal("100")))
            findings_specs.append(
                {
                    "finding_type": "unusually_low_quote",
                    "severity": "high",
                    "confidence": "high",
                    "title": f"Quoted amount is {below_pct}% below minimum reasonable benchmark",
                    "explanation": (
                        f"The quoted amount ({est_curr} {converted_amount:,.2f}) is {below_pct}% "
                        f"below the independent minimum reasonable cost ({est_curr} {min_cost:,.2f}). "
                        f"This warrants checking whether key deliverables, QA, or post-launch support were excluded."
                    ),
                    "evidence": {
                        "quoted_amount_normalized": float(converted_amount),
                        "minimum_estimate": float(min_cost),
                        "below_minimum_pct": below_pct,
                    },
                    "suggested_question": (
                        "Can you confirm in writing that testing, security hardening, deployment, "
                        "and documentation are included in this quoted price?"
                    ),
                }
            )

    # 2. Deliverable & scope completeness checks
    combined_text = " ".join(
        [
            quotation.scope_summary or "",
            " ".join(quotation.modules or []),
            quotation.infrastructure or "",
            quotation.maintenance_terms or "",
            quotation.support_terms or "",
            " ".join(li.title for li in quotation.line_items),
        ]
    ).lower()

    if quotation.scope_summary == "not found" or len(quotation.modules or []) == 0:
        findings_specs.append(
            {
                "finding_type": "unclear_scope",
                "severity": "high",
                "confidence": "medium",
                "title": "Scope summary or module breakdown is unclear / not found",
                "explanation": "The quotation does not list an explicit module-by-module scope breakdown.",
                "evidence": {
                    "scope_summary": quotation.scope_summary,
                    "modules_count": len(quotation.modules or []),
                },
                "suggested_question": "Please provide an itemized module and acceptance-criteria list.",
            }
        )

    deliverable_checks = [
        ("missing_testing", ("test", "qa", "quality assurance"), "No explicit mention of QA / testing in quotation scope", "Is end-to-end QA, regression, and UAT testing included in the fixed quote?"),
        ("missing_security", ("security", "auth", "rbac", "ssl", "owasp", "audit"), "No explicit mention of security testing or hardening", "What security controls (auth, encryption, vulnerability testing) are included?"),
        ("missing_documentation", ("doc", "documentation", "handover", "runbook"), "No explicit mention of technical or handover documentation", "Will architecture docs, API specs, and deployment runbooks be delivered?"),
        ("missing_deployment", ("deploy", "ci/cd", "production", "devops", "hosting"), "No explicit mention of production deployment or CI/CD setup", "Does the quote cover production deployment, CI/CD pipelines, and environment setup?"),
    ]
    for ftype, keywords, title, question in deliverable_checks:
        if not any(kw in combined_text for kw in keywords):
            findings_specs.append(
                {
                    "finding_type": ftype,
                    "severity": "medium",
                    "confidence": "medium",
                    "title": title,
                    "explanation": f"Keyword check across extracted quotation scope and line items found no reference to {ftype.replace('missing_', '')}.",
                    "evidence": {"checked_keywords": list(keywords), "matched": False},
                    "suggested_question": question,
                }
            )

    if quotation.maintenance_terms == "not found" and quotation.support_terms == "not found":
        findings_specs.append(
            {
                "finding_type": "maintenance_gap",
                "severity": "medium",
                "confidence": "high",
                "title": "Post-launch maintenance and support terms not found",
                "explanation": "Neither maintenance terms nor ongoing support SLA terms were found in the quotation.",
                "evidence": {
                    "maintenance_terms": quotation.maintenance_terms,
                    "support_terms": quotation.support_terms,
                },
                "suggested_question": "What are the warranty period, bug-fix SLA, and post-launch AMC costs?",
            }
        )

    # 3. Recurring charges / exclusions check
    has_recurring_line = any(li.is_recurring for li in quotation.line_items)
    if (quotation.recurring_charges and Decimal(str(quotation.recurring_charges)) > 0) or has_recurring_line:
        findings_specs.append(
            {
                "finding_type": "hidden_recurring_charges",
                "severity": "medium",
                "confidence": "high",
                "title": "Recurring charges detected — verify total 12-month TCO",
                "explanation": (
                    f"Recurring charges ({quotation.recurring_charges or 'line-item'}) were identified. "
                    f"Compare these against the independent monthly operating estimate ({est_curr} "
                    f"{estimate.scenarios['expected']['recurring_monthly_cost']:,.2f}/mo)."
                ),
                "evidence": {
                    "quoted_recurring_charges": float(quotation.recurring_charges)
                    if quotation.recurring_charges is not None
                    else None,
                    "estimate_monthly_ops": estimate.scenarios["expected"]["recurring_monthly_cost"],
                },
                "suggested_question": "Are these recurring fees mandatory vendor lock-in charges or pass-through cloud/API costs?",
            }
        )

    # 4. Duplicate line-item check
    seen_titles: Dict[str, Decimal] = {}
    for li in quotation.line_items:
        norm = li.title.strip().lower()
        if norm in seen_titles:
            findings_specs.append(
                {
                    "finding_type": "duplicate_charges",
                    "severity": "medium",
                    "confidence": "high",
                    "title": f"Potential duplicate line item: '{li.title}'",
                    "explanation": f"Line item '{li.title}' appears multiple times in the quotation.",
                    "evidence": {"line_item": li.title, "amount": float(li.amount)},
                    "suggested_question": f"Please clarify why '{li.title}' is billed more than once.",
                }
            )
            break
        seen_titles[norm] = Decimal(str(li.amount))

    # 5. Timeline realism check
    if quotation.timeline_weeks is not None and exp_weeks > 0:
        q_weeks = Decimal(str(quotation.timeline_weeks))
        if q_weeks < exp_weeks * Decimal("0.60"):
            findings_specs.append(
                {
                    "finding_type": "unrealistic_timeline",
                    "severity": "medium",
                    "confidence": "medium",
                    "title": f"Proposed timeline ({q_weeks} wks) is shorter than expected ({exp_weeks} wks)",
                    "explanation": (
                        f"The vendor's {q_weeks}-week timeline is over 40% shorter than the "
                        f"deterministic {exp_weeks}-week baseline. Verify staffing size and QA overlap."
                    ),
                    "evidence": {
                        "quoted_timeline_weeks": float(q_weeks),
                        "expected_timeline_weeks": float(exp_weeks),
                    },
                    "suggested_question": "How many full-time engineers will be allocated in parallel to meet this schedule?",
                }
            )

    # 6. Statistical outlier check ONLY when 3+ quotes exist for the project (no ML)
    if converted_amount is not None:
        other_quotes = db.scalars(
            select(Quotation).where(
                Quotation.project_id == quotation.project_id,
                Quotation.organization_id == quotation.organization_id,
                Quotation.quoted_amount.is_not(None),
                Quotation.currency == q_curr,
            )
        ).all()
        amounts = [float(q.quoted_amount) for q in other_quotes if q.quoted_amount is not None]
        if len(amounts) >= 3:
            avg_q = mean(amounts)
            sd_q = stdev(amounts)
            if sd_q > 0:
                z_score = (float(quotation.quoted_amount) - avg_q) / sd_q
                if abs(z_score) >= 1.5:
                    findings_specs.append(
                        {
                            "finding_type": "statistical_outlier",
                            "severity": "low",
                            "confidence": "medium",
                            "title": f"Statistical outlier among {len(amounts)} project quotes (z={z_score:.2f})",
                            "explanation": (
                                f"Across {len(amounts)} quotes in {q_curr}, this quote sits {abs(z_score):.2f} "
                                f"standard deviations from the group mean ({avg_q:,.2f}). This is a neutral statistical indicator to review."
                            ),
                            "evidence": {
                                "quote_count": len(amounts),
                                "mean_quote": round(avg_q, 2),
                                "z_score": round(z_score, 2),
                            },
                            "suggested_question": "Review scope assumptions against the other vendor proposals.",
                        }
                    )

    # Replace existing findings for this quotation
    db.execute(delete(RiskFinding).where(RiskFinding.quotation_id == quotation.id))
    for spec in findings_specs:
        db.add(
            RiskFinding(
                organization_id=quotation.organization_id,
                project_id=quotation.project_id,
                quotation_id=quotation.id,
                finding_type=spec["finding_type"],
                severity=spec["severity"],
                confidence=spec["confidence"],
                title=spec["title"],
                explanation=spec["explanation"],
                evidence=spec["evidence"],
                suggested_question=spec["suggested_question"],
            )
        )

    summary = {
        "estimate_id": str(estimate.id),
        "estimate_currency": est_curr,
        "minimum_estimate": float(min_cost),
        "expected_estimate": float(exp_cost),
        "premium_estimate": float(prem_cost),
        "quoted_amount_original": float(quotation.quoted_amount) if quotation.quoted_amount is not None else None,
        "quoted_currency_original": q_curr,
        "quoted_amount_normalized": float(converted_amount) if converted_amount is not None else None,
        "variance_vs_expected_pct": variance_pct,
        "fx_conversion": fx_info,
        "findings_count": len(findings_specs),
    }
    quotation.estimate_id = estimate.id
    quotation.comparison_summary = summary
    quotation.status = "compared"
    return summary
