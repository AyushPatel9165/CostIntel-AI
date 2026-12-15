from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.company import Company
from app.models.costing import EstimationConfig


def _q2(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


DEFAULT_WEIGHTS: Dict[str, Decimal] = {
    "company_weight_specialization": Decimal("0.30"),
    "company_weight_portfolio": Decimal("0.20"),
    "company_weight_certifications": Decimal("0.15"),
    "company_weight_reviews": Decimal("0.15"),
    "company_weight_location": Decimal("0.10"),
    "company_weight_coverage": Decimal("0.10"),
}


@dataclass(frozen=True)
class FactorContribution:
    factor: str
    weight: float
    raw_score: Optional[float]
    contribution: float
    status: str  # "known" | "unknown"
    explanation: str


@dataclass(frozen=True)
class CompanyScoreResult:
    overall_score: float
    data_coverage_pct: float
    factor_contributions: List[FactorContribution]


def load_company_weights(db: Session) -> Dict[str, Decimal]:
    weights = dict(DEFAULT_WEIGHTS)
    rows = db.scalars(
        select(EstimationConfig).where(
            EstimationConfig.config_key.in_(list(DEFAULT_WEIGHTS.keys())),
            EstimationConfig.is_active.is_(True),
        )
    ).all()
    for r in rows:
        weights[r.config_key] = Decimal(str(r.value))
    return weights


def compute_company_score(
    company: Company,
    *,
    weights: Dict[str, Decimal],
    target_technology: Optional[str] = None,
    target_category: Optional[str] = None,
    target_country: Optional[str] = None,
    target_city: Optional[str] = None,
) -> CompanyScoreResult:
    """Compute transparent, explainable company score.

    Missing data is treated as 'unknown' and excluded from the denominator so
    incomplete public profiles are never penalized as poor quality.
    """
    profile_checks = [
        bool(company.official_website),
        bool(company.country),
        bool(company.company_category),
        bool(company.technology_specialization),
        bool(company.public_team_size),
        bool(company.delivery_model),
        bool(company.support_model),
        len(company.services) > 0,
        len(company.portfolio) > 0,
        len(company.reviews) > 0,
        len(company.certifications) > 0,
    ]
    coverage_pct = float(
        _q2((Decimal(sum(1 for x in profile_checks if x)) / Decimal(len(profile_checks))) * Decimal("100"))
    )

    factors: List[tuple[str, Decimal, Optional[Decimal], str]] = []

    # 1. Specialization match
    techs = {t.lower() for t in (company.technology_specialization or [])}
    services_text = " ".join(s.service_name.lower() + " " + s.category.lower() for s in company.services)
    if not techs and not services_text:
        factors.append(
            ("specialization_match", weights["company_weight_specialization"], None, "No public tech/service data (unknown).")
        )
    else:
        score = Decimal("70.00")
        notes = []
        if target_technology and any(target_technology.lower() in t for t in techs):
            score += Decimal("20.00")
            notes.append(f"matches {target_technology}")
        if target_category and (
            target_category.lower() in company.company_category.lower()
            or target_category.lower() in services_text
        ):
            score += Decimal("10.00")
            notes.append(f"matches {target_category}")
        score = min(Decimal("100.00"), score)
        factors.append(
            (
                "specialization_match",
                weights["company_weight_specialization"],
                score,
                "Evaluated from listed technologies & services" + (f" ({', '.join(notes)})" if notes else "."),
            )
        )

    # 2. Relevant portfolio
    if not company.portfolio:
        factors.append(
            ("relevant_portfolio", weights["company_weight_portfolio"], None, "No public portfolio listed (unknown; not penalized).")
        )
    else:
        p_score = min(Decimal("100.00"), Decimal("65.00") + Decimal(len(company.portfolio) * 10))
        factors.append(
            (
                "relevant_portfolio",
                weights["company_weight_portfolio"],
                p_score,
                f"{len(company.portfolio)} public portfolio/case study item(s) with source URLs.",
            )
        )

    # 3. Certifications
    if not company.certifications:
        factors.append(
            ("certifications", weights["company_weight_certifications"], None, "No public certifications listed (unknown; not penalized).")
        )
    else:
        c_score = min(Decimal("100.00"), Decimal("70.00") + Decimal(len(company.certifications) * 15))
        factors.append(
            (
                "certifications",
                weights["company_weight_certifications"],
                c_score,
                f"{len(company.certifications)} public certification(s) recorded.",
            )
        )

    # 4. Review credibility (requires platform, date, count; never treats directory listing alone as proof)
    if not company.reviews:
        factors.append(
            ("review_credibility", weights["company_weight_reviews"], None, "No public third-party reviews recorded (unknown; not penalized).")
        )
    else:
        avg_rating = sum(Decimal(str(r.rating)) for r in company.reviews) / Decimal(len(company.reviews))
        total_reviews = sum(r.review_count for r in company.reviews)
        volume_bonus = Decimal("15.00") if total_reviews >= 10 else Decimal("5.00")
        r_score = min(Decimal("100.00"), ((avg_rating / Decimal("5.00")) * Decimal("85.00")) + volume_bonus)
        factors.append(
            (
                "review_credibility",
                weights["company_weight_reviews"],
                _q2(r_score),
                f"Average rating { _q2(avg_rating) }/5 across {total_reviews} sourced review(s).",
            )
        )

    # 5. Location match
    if target_country:
        loc_match = company.country.lower() == target_country.lower() or any(
            loc.country.lower() == target_country.lower() for loc in company.locations
        )
        city_match = bool(
            target_city
            and (
                (company.city and company.city.lower() == target_city.lower())
                or any(loc.city and loc.city.lower() == target_city.lower() for loc in company.locations)
            )
        )
        l_score = Decimal("100.00") if city_match else (Decimal("85.00") if loc_match else Decimal("55.00"))
        factors.append(
            (
                "location_match",
                weights["company_weight_location"],
                l_score,
                f"Company location {company.city or ''}, {company.country} vs target {target_city or ''}, {target_country}.",
            )
        )
    else:
        factors.append(
            ("location_match", weights["company_weight_location"], Decimal("80.00"), f"Located in {company.city or ''}, {company.country}.")
        )

    # 6. Data coverage
    factors.append(
        (
            "data_coverage",
            weights["company_weight_coverage"],
            Decimal(str(coverage_pct)),
            f"{coverage_pct}% of public profile fields have sourced data.",
        )
    )

    known_weight_sum = sum(w for _, w, s, _ in factors if s is not None)
    contributions: List[FactorContribution] = []
    overall = Decimal("0.00")

    for name, weight, raw_score, explanation in factors:
        if raw_score is None or known_weight_sum == 0:
            contributions.append(
                FactorContribution(
                    factor=name,
                    weight=float(weight),
                    raw_score=None,
                    contribution=0.0,
                    status="unknown",
                    explanation=explanation,
                )
            )
        else:
            norm_weight = weight / known_weight_sum
            contrib = _q2(raw_score * norm_weight)
            overall += contrib
            contributions.append(
                FactorContribution(
                    factor=name,
                    weight=float(weight),
                    raw_score=float(_q2(raw_score)),
                    contribution=float(contrib),
                    status="known",
                    explanation=explanation,
                )
            )

    return CompanyScoreResult(
        overall_score=float(_q2(overall)),
        data_coverage_pct=coverage_pct,
        factor_contributions=contributions,
    )
