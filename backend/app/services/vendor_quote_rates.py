import csv
import hashlib
import io
import statistics
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, ValidationError, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.costing import DeveloperRole, PricingSource, RateType, RegionalRate
from app.models.pricing_data import VendorQuoteRateStaging
from app.models.quotation import Quotation, QuotationLineItem
from app.schemas.pricing_data import SUPPORTED_CURRENCIES, SUPPORTED_REGIONS, normalize_region
from app.services.audit import record_audit_log

MIN_DISTINCT_VENDORS = 3


class VendorQuoteCsvRow(BaseModel):
    role_code: str = Field(min_length=2, max_length=80)
    region: str
    city: Optional[str] = None
    currency: str
    hourly_rate: Decimal = Field(gt=0)
    rate_type: str = Field(pattern="^(agency|consulting|enterprise)$")
    unit: str = Field(default="hourly", pattern="^hourly$")
    source_name: str = Field(default="Authorized vendor quotation", min_length=2, max_length=255)
    verification_status: str = Field(default="self_reported", pattern="^self_reported$")
    collection_date: date
    effective_date: Optional[date] = None
    quote_reference: str = Field(min_length=2, max_length=120)
    consent_flag: bool

    @field_validator("region")
    @classmethod
    def _region(cls, v: str) -> str:
        norm = normalize_region(v)
        if norm not in SUPPORTED_REGIONS:
            raise ValueError(f"Unsupported region '{norm}'")
        return norm

    @field_validator("city")
    @classmethod
    def _city(cls, v: Optional[str]) -> Optional[str]:
        if v is None or not v.strip():
            return None
        return v.strip()

    @field_validator("currency")
    @classmethod
    def _curr(cls, v: str) -> str:
        c = v.strip().upper()
        if c not in SUPPORTED_CURRENCIES:
            raise ValueError(f"Unsupported currency '{c}'")
        return c


def _fingerprint(raw_identifier: str) -> str:
    return hashlib.sha256(raw_identifier.strip().lower().encode("utf-8")).hexdigest()[:32]


def import_vendor_quote_rates_csv(
    db: Session,
    *,
    raw_bytes: bytes,
    organization_id: uuid.UUID,
    user_id: uuid.UUID,
    dry_run: bool = True,
) -> Dict[str, Any]:
    """Validate and stage anonymized vendor quote rates (requires consent_flag=True on every row)."""
    text = raw_bytes.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))
    roles_by_code = {r.code: r for r in db.scalars(select(DeveloperRole)).all()}

    valid_rows: List[VendorQuoteCsvRow] = []
    row_errors: List[Dict[str, Any]] = []
    total = 0

    for idx, raw in enumerate(reader, start=2):
        total += 1
        cleaned = {k.strip(): (v.strip() if isinstance(v, str) else v) for k, v in raw.items() if k}
        consent_raw = str(cleaned.get("consent_flag", "")).lower()
        if consent_raw in {"true", "1", "yes"}:
            cleaned["consent_flag"] = True
        elif consent_raw in {"false", "0", "no", ""}:
            cleaned["consent_flag"] = False

        try:
            row = VendorQuoteCsvRow.model_validate(cleaned)
            if not row.consent_flag:
                raise ValueError("Vendor consent_flag=true is required for benchmark staging")
            if row.role_code not in roles_by_code:
                raise ValueError(f"Unknown role_code '{row.role_code}'")
            valid_rows.append(row)
        except (ValidationError, ValueError) as exc:
            row_errors.append({"row": idx, "error": str(exc)})

    staged_ids: List[str] = []
    if not dry_run and not row_errors and valid_rows:
        for row in valid_rows:
            rec = VendorQuoteRateStaging(
                organization_id=organization_id,
                quotation_id=None,
                quote_reference=row.quote_reference,
                vendor_fingerprint=_fingerprint(row.quote_reference),
                role_code=row.role_code,
                region=row.region,
                city=row.city,
                rate_type=row.rate_type,
                currency=row.currency,
                hourly_rate=row.hourly_rate,
                collection_date=row.collection_date,
                consent_flag=True,
                review_status="pending",
            )
            db.add(rec)
            db.flush()
            staged_ids.append(str(rec.id))
        record_audit_log(
            db,
            action="admin.vendor_quote_staging_import",
            resource_type="vendor_quote_rate_staging",
            resource_id=staged_ids[0],
            organization_id=organization_id,
            user_id=user_id,
            details={"staged_count": len(staged_ids)},
        )
        db.commit()

    return {
        "dry_run": dry_run,
        "status": "failed" if row_errors else ("dry_run" if dry_run else "staged"),
        "total_rows": total,
        "valid_rows": len(valid_rows),
        "invalid_rows": len(row_errors),
        "row_errors": row_errors,
        "staged_ids": staged_ids,
    }


def extract_staging_rates_from_quotation(
    db: Session,
    *,
    quotation: Quotation,
    organization_id: uuid.UUID,
    user_id: uuid.UUID,
    region: str,
    city: Optional[str],
    rate_type: str,
    consent_flag: bool,
) -> List[VendorQuoteRateStaging]:
    """Extract anonymized role-wise rates from a quotation's line items into staging."""
    if not consent_flag:
        raise ValueError("Vendor consent is required before staging quotation rates for benchmarking")

    roles = db.scalars(select(DeveloperRole)).all()
    role_codes = {r.code for r in roles}
    line_items = db.scalars(
        select(QuotationLineItem).where(QuotationLineItem.quotation_id == quotation.id)
    ).all()

    created: List[VendorQuoteRateStaging] = []
    fp = _fingerprint(f"{quotation.vendor_name}:{quotation.id}")
    quote_ref = f"Q-{str(quotation.id)[:8]}"
    col_date = date.today()
    norm_region = normalize_region(region)

    import re

    for li in line_items:
        hourly_val: Optional[Decimal] = None
        if li.category == "hourly_rate" and li.amount and li.amount > 0:
            hourly_val = Decimal(str(li.amount))
        elif li.notes:
            m = re.search(r"(\d+(?:\.\d+)?)\s*(?:/hr|per hour|hourly)", li.notes, re.I)
            if m:
                hourly_val = Decimal(m.group(1))
        if not hourly_val or hourly_val <= 0:
            continue
        matched_code = None
        title_l = (li.title or "").lower()
        for code in role_codes:
            if code in title_l or code.replace("_", " ") in title_l:
                matched_code = code
                break
        if matched_code is None:
            continue
        rec = VendorQuoteRateStaging(
            organization_id=organization_id,
            quotation_id=quotation.id,
            quote_reference=quote_ref,
            vendor_fingerprint=fp,
            role_code=matched_code,
            region=norm_region,
            city=city.strip() if city and city.strip() else None,
            rate_type=rate_type.lower(),
            currency=quotation.currency.upper(),
            hourly_rate=hourly_val,
            collection_date=col_date,
            consent_flag=True,
            review_status="pending",
        )
        db.add(rec)
        created.append(rec)

    if created:
        record_audit_log(
            db,
            action="admin.vendor_quote_extract_staging",
            resource_type="quotation",
            resource_id=str(quotation.id),
            organization_id=organization_id,
            user_id=user_id,
            details={"staged_count": len(created)},
        )
        db.commit()
        for r in created:
            db.refresh(r)
    return created


def review_and_publish_staging_rates(
    db: Session,
    *,
    staging_ids: List[uuid.UUID],
    action: str,
    organization_id: uuid.UUID,
    admin_user_id: uuid.UUID,
    dry_run: bool = False,
) -> Dict[str, Any]:
    """Admin review of staged vendor rates; publishes to regional_rates only when >= 3 distinct vendors approve."""
    if action not in {"approve", "reject"}:
        raise ValueError("action must be 'approve' or 'reject'")

    rows = db.scalars(
        select(VendorQuoteRateStaging).where(
            VendorQuoteRateStaging.id.in_(staging_ids),
            VendorQuoteRateStaging.organization_id == organization_id,
        )
    ).all()
    if len(rows) != len(staging_ids):
        raise LookupError("One or more staging records not found in organization")

    for r in rows:
        if not r.consent_flag and action == "approve":
            raise ValueError("Cannot approve staging row without vendor consent_flag=True")

    if action == "reject":
        if not dry_run:
            now = datetime.now(timezone.utc)
            for r in rows:
                r.review_status = "rejected"
                r.reviewed_by_user_id = admin_user_id
                r.reviewed_at = now
            db.commit()
        return {"action": "reject", "dry_run": dry_run, "updated": len(rows), "buckets": []}

    now = datetime.now(timezone.utc)
    if not dry_run:
        for r in rows:
            r.review_status = "approved"
            r.reviewed_by_user_id = admin_user_id
            r.reviewed_at = now
        db.flush()

    # Evaluate distinct vendor counts per (role_code, region, city, rate_type, currency)
    buckets_seen = {(r.role_code, r.region, r.city, r.rate_type, r.currency) for r in rows}
    bucket_results: List[Dict[str, Any]] = []
    roles_by_code = {r.code: r for r in db.scalars(select(DeveloperRole)).all()}

    for role_code, region, city, rate_type, currency in sorted(buckets_seen, key=lambda x: (x[0], x[1], x[2] or "")):
        # Gather all approved (or simulated-approved if dry_run) rows in this bucket
        all_bucket_rows = db.scalars(
            select(VendorQuoteRateStaging).where(
                VendorQuoteRateStaging.role_code == role_code,
                VendorQuoteRateStaging.region == region,
                VendorQuoteRateStaging.city == city,
                VendorQuoteRateStaging.rate_type == rate_type,
                VendorQuoteRateStaging.currency == currency,
                VendorQuoteRateStaging.consent_flag.is_(True),
                (
                    VendorQuoteRateStaging.review_status == "approved"
                    if not dry_run
                    else (
                        (VendorQuoteRateStaging.review_status == "approved")
                        | (VendorQuoteRateStaging.id.in_(staging_ids))
                    )
                ),
            )
        ).all()

        # Deduplicate per distinct vendor_fingerprint (use vendor median if multiple rows)
        by_vendor: Dict[str, List[Decimal]] = {}
        latest_date = date.today()
        for br in all_bucket_rows:
            by_vendor.setdefault(br.vendor_fingerprint, []).append(Decimal(str(br.hourly_rate)))
            if br.collection_date > latest_date:
                latest_date = br.collection_date

        vendor_medians = [Decimal(str(statistics.median(v))) for v in by_vendor.values()]
        sample_count = len(vendor_medians)

        if sample_count < MIN_DISTINCT_VENDORS:
            bucket_results.append(
                {
                    "role_code": role_code,
                    "region": region,
                    "city": city,
                    "rate_type": rate_type,
                    "currency": currency,
                    "status": "insufficient_data",
                    "sample_count": sample_count,
                    "required_samples": MIN_DISTINCT_VENDORS,
                    "message": f"Only {sample_count}/{MIN_DISTINCT_VENDORS} distinct vendors approved; DEMO rate retained.",
                }
            )
            continue

        med_val = Decimal(str(round(statistics.median(vendor_medians), 2)))
        min_val = min(vendor_medians)
        max_val = max(vendor_medians)

        if not dry_run:
            src = db.scalar(
                select(PricingSource).where(PricingSource.name == "Authorized vendor quotation")
            )
            if src is None:
                src = PricingSource(
                    name="Authorized vendor quotation",
                    source_type="vendor_quote_aggregate",
                    source_url=None,
                    license="Vendor Benchmarking Consent (Anonymized Aggregate N>=3)",
                    region=region,
                    currency=currency,
                    collection_date=latest_date,
                    verification_status="self_reported",
                    is_demo=False,
                )
                db.add(src)
                db.flush()

            role_obj = roles_by_code[role_code]
            existing_rr = db.scalar(
                select(RegionalRate).where(
                    RegionalRate.role_id == role_obj.id,
                    RegionalRate.source_id == src.id,
                    RegionalRate.region == region,
                    RegionalRate.city == city,
                    RegionalRate.rate_type == RateType(rate_type),
                    RegionalRate.currency == currency,
                    RegionalRate.is_demo.is_(False),
                )
            )
            if existing_rr is None:
                db.add(
                    RegionalRate(
                        role_id=role_obj.id,
                        source_id=src.id,
                        region=region,
                        city=city,
                        rate_type=RateType(rate_type),
                        currency=currency,
                        unit="hourly",
                        hourly_rate=med_val,
                        sample_count=sample_count,
                        min_rate=min_val,
                        max_rate=max_val,
                        collection_date=latest_date,
                        effective_date=latest_date,
                        verification_status="self_reported",
                        is_demo=False,
                    )
                )
            else:
                existing_rr.hourly_rate = med_val
                existing_rr.sample_count = sample_count
                existing_rr.min_rate = min_val
                existing_rr.max_rate = max_val
                existing_rr.collection_date = latest_date
                existing_rr.effective_date = latest_date

        bucket_results.append(
            {
                "role_code": role_code,
                "region": region,
                "city": city,
                "rate_type": rate_type,
                "currency": currency,
                "status": "sourced" if not dry_run else "would_publish",
                "sample_count": sample_count,
                "median_rate": float(med_val),
                "min_rate": float(min_val),
                "max_rate": float(max_val),
            }
        )

    if not dry_run:
        record_audit_log(
            db,
            action="admin.vendor_quote_staging_review",
            resource_type="vendor_quote_rate_staging",
            resource_id=str(rows[0].id),
            organization_id=organization_id,
            user_id=admin_user_id,
            details={"action": action, "buckets": bucket_results},
        )
        db.commit()

    return {"action": action, "dry_run": dry_run, "updated": len(rows), "buckets": bucket_results}
