import csv
import io
import re
import uuid
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, ValidationError, field_validator, model_validator
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.costing.salary_converter import convert_salary_to_productive_hourly_rate
from app.models.costing import DeveloperRole, EstimationConfig, PricingSource, RateType, RegionalRate
from app.models.pricing_data import (
    CloudPricing,
    DatasetInventory,
    ExchangeRate,
    ImportBatch,
    LlmApiPricing,
)
from app.schemas.pricing_data import (
    INDIA_CITIES,
    SUPPORTED_CURRENCIES,
    SUPPORTED_REGIONS,
    VERIFICATION_STATUSES,
    normalize_region,
)
from app.services.audit import record_audit_log

UPLOAD_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "uploads" / "imports"

SUPPORTED_TEMPLATES = {
    "salary_benchmarks",
    "freelancer_rates",
    "agency_rates",
    "cloud_pricing",
    "llm_api_pricing",
    "exchange_rates",
}


class _BaseRateCsvRow(BaseModel):
    role_code: str = Field(min_length=2, max_length=80)
    region: str
    city: Optional[str] = None
    currency: str
    source_name: str = Field(min_length=2, max_length=255)
    source_url: str = Field(min_length=4, max_length=500)
    collection_date: date
    effective_date: date
    expires_at: Optional[date] = None
    verification_status: str
    license: Optional[str] = None
    is_demo: bool = False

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

    @field_validator("source_url")
    @classmethod
    def _source_url(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned or cleaned.lower() in {"none", "na", "n/a", "null", "-"}:
            raise ValueError("source_url is required and cannot be empty or placeholder")
        return cleaned

    @model_validator(mode="after")
    def _require_source_when_non_demo(self) -> "_BaseRateCsvRow":
        if not self.is_demo and not self.source_url.lower().startswith(("http://", "https://")):
            raise ValueError("is_demo=False requires a valid http:// or https:// source_url")
        return self

    @field_validator("verification_status")
    @classmethod
    def _verif(cls, v: str) -> str:
        s = v.strip().lower()
        if s not in VERIFICATION_STATUSES:
            raise ValueError(f"Invalid verification_status '{s}'")
        return s


class SalaryBenchmarkRow(_BaseRateCsvRow):
    rate_type: str = Field(pattern="^employee$")
    unit: str = Field(pattern="^annual$")
    annual_salary: Decimal = Field(gt=0)


class FreelancerRateRow(_BaseRateCsvRow):
    rate_type: str = Field(pattern="^freelancer$")
    unit: str = Field(pattern="^hourly$")
    hourly_rate: Decimal = Field(gt=0)


class AgencyRateRow(_BaseRateCsvRow):
    rate_type: str = Field(pattern="^(agency|consulting|enterprise)$")
    unit: str = Field(pattern="^hourly$")
    hourly_rate: Decimal = Field(gt=0)


class CloudPricingRow(BaseModel):
    provider: str = Field(min_length=2, max_length=80)
    service_name: str = Field(min_length=2, max_length=150)
    region: str
    unit: str = Field(min_length=1, max_length=60)
    price_per_unit: Decimal = Field(ge=0)
    currency: str
    source_name: str = Field(min_length=2, max_length=255)
    source_url: str = Field(min_length=4, max_length=500)
    collection_date: date
    effective_date: date
    expires_at: Optional[date] = None
    verification_status: str
    license: Optional[str] = None
    is_demo: bool = False

    @field_validator("currency")
    @classmethod
    def _curr(cls, v: str) -> str:
        c = v.strip().upper()
        if c not in SUPPORTED_CURRENCIES:
            raise ValueError(f"Unsupported currency '{c}'")
        return c

    @field_validator("source_url")
    @classmethod
    def _source_url(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned or cleaned.lower() in {"none", "na", "n/a", "null", "-"}:
            raise ValueError("source_url is required and cannot be empty or placeholder")
        return cleaned

    @model_validator(mode="after")
    def _require_source_when_non_demo(self) -> "_BaseRateCsvRow":
        if not self.is_demo and not self.source_url.lower().startswith(("http://", "https://")):
            raise ValueError("is_demo=False requires a valid http:// or https:// source_url")
        return self

    @field_validator("verification_status")
    @classmethod
    def _verif(cls, v: str) -> str:
        s = v.strip().lower()
        if s not in VERIFICATION_STATUSES:
            raise ValueError(f"Invalid verification_status '{s}'")
        return s


class LlmApiPricingRow(BaseModel):
    provider: str = Field(min_length=2, max_length=80)
    model_name: str = Field(min_length=2, max_length=150)
    input_price_per_1m_tokens: Decimal = Field(ge=0)
    output_price_per_1m_tokens: Decimal = Field(ge=0)
    currency: str
    source_name: str = Field(min_length=2, max_length=255)
    source_url: str = Field(min_length=4, max_length=500)
    collection_date: date
    effective_date: date
    expires_at: Optional[date] = None
    verification_status: str
    license: Optional[str] = None
    is_demo: bool = False

    @field_validator("currency")
    @classmethod
    def _curr(cls, v: str) -> str:
        c = v.strip().upper()
        if c not in SUPPORTED_CURRENCIES:
            raise ValueError(f"Unsupported currency '{c}'")
        return c

    @field_validator("source_url")
    @classmethod
    def _source_url(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned or cleaned.lower() in {"none", "na", "n/a", "null", "-"}:
            raise ValueError("source_url is required and cannot be empty or placeholder")
        return cleaned

    @model_validator(mode="after")
    def _require_source_when_non_demo(self) -> "_BaseRateCsvRow":
        if not self.is_demo and not self.source_url.lower().startswith(("http://", "https://")):
            raise ValueError("is_demo=False requires a valid http:// or https:// source_url")
        return self

    @field_validator("verification_status")
    @classmethod
    def _verif(cls, v: str) -> str:
        s = v.strip().lower()
        if s not in VERIFICATION_STATUSES:
            raise ValueError(f"Invalid verification_status '{s}'")
        return s


class ExchangeRateRow(BaseModel):
    base_currency: str
    target_currency: str
    rate: Decimal = Field(gt=0)
    rate_timestamp: datetime
    source_name: str = Field(min_length=2, max_length=255)
    source_url: str = Field(min_length=4, max_length=500)
    license: Optional[str] = None
    is_demo: bool = False

    @field_validator("base_currency", "target_currency")
    @classmethod
    def _curr(cls, v: str) -> str:
        c = v.strip().upper()
        if c not in SUPPORTED_CURRENCIES:
            raise ValueError(f"Unsupported currency '{c}'")
        return c


TEMPLATE_ROW_MODELS = {
    "salary_benchmarks": SalaryBenchmarkRow,
    "freelancer_rates": FreelancerRateRow,
    "agency_rates": AgencyRateRow,
    "cloud_pricing": CloudPricingRow,
    "llm_api_pricing": LlmApiPricingRow,
    "exchange_rates": ExchangeRateRow,
}


def _safe_filename(name: str) -> str:
    return re.sub(r"[^a-zA-Z0-9._-]+", "_", name or "upload.csv")[:120]


def _get_or_create_source(
    db: Session,
    *,
    source_name: str,
    source_url: Optional[str],
    region: str,
    currency: str,
    collection_date: date,
    verification_status: str,
    is_demo: bool,
    license_name: Optional[str] = None,
) -> PricingSource:
    existing = db.scalar(select(PricingSource).where(PricingSource.name == source_name))
    if existing is not None:
        if license_name and not existing.license:
            existing.license = license_name
        return existing
    src = PricingSource(
        name=source_name,
        source_type="csv_import",
        source_url=source_url,
        license=license_name,
        region=region,
        currency=currency,
        collection_date=collection_date,
        verification_status=verification_status,
        is_demo=is_demo,
    )
    db.add(src)
    db.flush()
    return src


def _load_salary_conversion_params(db: Session) -> Dict[str, Decimal]:
    defaults = {
        "salary_benefits_multiplier": Decimal("1.2000"),
        "salary_overhead_multiplier": Decimal("1.1500"),
        "salary_utilization_rate": Decimal("0.7500"),
        "salary_annual_working_hours": Decimal("1920.0000"),
    }
    rows = db.scalars(
        select(EstimationConfig).where(
            EstimationConfig.config_key.in_(list(defaults.keys())),
            EstimationConfig.is_active.is_(True),
        )
    ).all()
    for r in rows:
        defaults[r.config_key] = Decimal(str(r.value))
    return defaults


def process_csv_import(
    db: Session,
    *,
    template_type: str,
    filename: str,
    raw_bytes: bytes,
    organization_id: uuid.UUID,
    user_id: uuid.UUID,
    dry_run: bool = False,
    expected_currency: Optional[str] = None,
) -> ImportBatch:
    """Validate, preserve original file, and (unless dry_run) commit CSV rows with batch ID."""
    if template_type not in SUPPORTED_TEMPLATES:
        raise ValueError(f"Unsupported template_type '{template_type}'")

    batch_id = uuid.uuid4()
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    stored_path = UPLOAD_DIR / f"{batch_id}_{_safe_filename(filename)}"
    stored_path.write_bytes(raw_bytes)

    text_stream = io.StringIO(raw_bytes.decode("utf-8-sig"))
    reader = csv.DictReader(text_stream)
    columns = reader.fieldnames or []

    row_model = TEMPLATE_ROW_MODELS[template_type]
    roles_by_code = {r.code: r for r in db.scalars(select(DeveloperRole)).all()}

    parsed_rows: List[BaseModel] = []
    row_errors: List[Dict[str, Any]] = []
    total_rows = 0
    seen_currencies: set[str] = set()
    if expected_currency:
        seen_currencies.add(expected_currency.strip().upper())

    for idx, raw_row in enumerate(reader, start=2):
        total_rows += 1
        cleaned = {k.strip(): (v.strip() if isinstance(v, str) else v) for k, v in raw_row.items() if k}
        if cleaned.get("expires_at") == "":
            cleaned["expires_at"] = None
        if cleaned.get("city") == "":
            cleaned["city"] = None

        if any(str(val).strip().upper() == "EXAMPLE_ROW" for val in cleaned.values() if val is not None):
            row_errors.append(
                {
                    "row_number": idx,
                    "field": "EXAMPLE_ROW",
                    "error": "Template EXAMPLE_ROW placeholder cannot be imported",
                }
            )
            continue

        try:
            validated = row_model.model_validate(cleaned)
        except ValidationError as exc:
            for err in exc.errors():
                loc = ".".join(str(x) for x in err["loc"])
                row_errors.append({"row_number": idx, "field": loc, "error": err["msg"]})
            continue

        # Domain-specific checks: role existence, India city check, currency mixing check
        if template_type in {"salary_benchmarks", "freelancer_rates", "agency_rates"}:
            if validated.role_code not in roles_by_code:
                row_errors.append(
                    {
                        "row_number": idx,
                        "field": "role_code",
                        "error": f"Unknown role_code '{validated.role_code}'",
                    }
                )
                continue
            if validated.region == "India" and validated.city and validated.city not in INDIA_CITIES:
                row_errors.append(
                    {
                        "row_number": idx,
                        "field": "city",
                        "error": f"Invalid India city '{validated.city}'. Allowed: {sorted(INDIA_CITIES)}",
                    }
                )
                continue

        if template_type != "exchange_rates":
            row_curr = validated.currency  # type: ignore[attr-defined]
            if seen_currencies and row_curr not in seen_currencies:
                row_errors.append(
                    {
                        "row_number": idx,
                        "field": "currency",
                        "error": (
                            f"Currency mixing rejected: found '{row_curr}', "
                            f"expected {sorted(seen_currencies)}"
                        ),
                    }
                )
                continue
            seen_currencies.add(row_curr)

        parsed_rows.append(validated)

    valid_rows = len(parsed_rows)
    invalid_rows = len(row_errors)
    status = "dry_run" if dry_run else ("committed" if invalid_rows == 0 else "failed")

    batch = ImportBatch(
        id=batch_id,
        organization_id=organization_id,
        uploaded_by_user_id=user_id,
        template_type=template_type,
        original_filename=filename,
        stored_file_path=str(stored_path),
        dry_run=dry_run,
        status=status,
        total_rows=total_rows,
        valid_rows=valid_rows,
        invalid_rows=invalid_rows,
        row_errors=row_errors,
    )
    db.add(batch)
    db.flush()

    if not dry_run and invalid_rows == 0 and valid_rows > 0:
        sal_params = _load_salary_conversion_params(db)
        for row in parsed_rows:
            if template_type == "salary_benchmarks":
                assert isinstance(row, SalaryBenchmarkRow)
                src = _get_or_create_source(
                    db,
                    source_name=row.source_name,
                    source_url=row.source_url,
                    region=row.region,
                    currency=row.currency,
                    collection_date=row.collection_date,
                    verification_status=row.verification_status,
                    is_demo=row.is_demo,
                    license_name=row.license,
                )
                conv = convert_salary_to_productive_hourly_rate(
                    annual_salary=row.annual_salary,
                    benefits_multiplier=sal_params["salary_benefits_multiplier"],
                    overhead_multiplier=sal_params["salary_overhead_multiplier"],
                    utilization_rate=sal_params["salary_utilization_rate"],
                    annual_working_hours=sal_params["salary_annual_working_hours"],
                )
                db.add(
                    RegionalRate(
                        role_id=roles_by_code[row.role_code].id,
                        source_id=src.id,
                        region=row.region,
                        city=row.city,
                        rate_type=RateType.EMPLOYEE,
                        currency=row.currency,
                        unit="annual",
                        hourly_rate=conv.productive_hourly_rate,
                        annual_salary=row.annual_salary,
                        collection_date=row.collection_date,
                        effective_date=row.effective_date,
                        expires_at=row.expires_at,
                        verification_status=row.verification_status,
                        is_demo=row.is_demo,
                        import_batch_id=batch.id,
                    )
                )
            elif template_type in {"freelancer_rates", "agency_rates"}:
                assert isinstance(row, (FreelancerRateRow, AgencyRateRow))
                src = _get_or_create_source(
                    db,
                    source_name=row.source_name,
                    source_url=row.source_url,
                    region=row.region,
                    currency=row.currency,
                    collection_date=row.collection_date,
                    verification_status=row.verification_status,
                    is_demo=row.is_demo,
                    license_name=row.license,
                )
                db.add(
                    RegionalRate(
                        role_id=roles_by_code[row.role_code].id,
                        source_id=src.id,
                        region=row.region,
                        city=row.city,
                        rate_type=RateType(row.rate_type),
                        currency=row.currency,
                        unit=row.unit,
                        hourly_rate=row.hourly_rate,
                        annual_salary=None,
                        collection_date=row.collection_date,
                        effective_date=row.effective_date,
                        expires_at=row.expires_at,
                        verification_status=row.verification_status,
                        is_demo=row.is_demo,
                        import_batch_id=batch.id,
                    )
                )
            elif template_type == "cloud_pricing":
                assert isinstance(row, CloudPricingRow)
                db.add(
                    CloudPricing(
                        provider=row.provider,
                        service_name=row.service_name,
                        region=row.region,
                        unit=row.unit,
                        price_per_unit=row.price_per_unit,
                        currency=row.currency,
                        source_name=row.source_name,
                        source_url=row.source_url,
                        collection_date=row.collection_date,
                        effective_date=row.effective_date,
                        expires_at=row.expires_at,
                        verification_status=row.verification_status,
                        is_demo=row.is_demo,
                        import_batch_id=batch.id,
                    )
                )
            elif template_type == "llm_api_pricing":
                assert isinstance(row, LlmApiPricingRow)
                db.add(
                    LlmApiPricing(
                        provider=row.provider,
                        model_name=row.model_name,
                        input_price_per_1m_tokens=row.input_price_per_1m_tokens,
                        output_price_per_1m_tokens=row.output_price_per_1m_tokens,
                        currency=row.currency,
                        source_name=row.source_name,
                        source_url=row.source_url,
                        collection_date=row.collection_date,
                        effective_date=row.effective_date,
                        expires_at=row.expires_at,
                        verification_status=row.verification_status,
                        is_demo=row.is_demo,
                        import_batch_id=batch.id,
                    )
                )
            elif template_type == "exchange_rates":
                assert isinstance(row, ExchangeRateRow)
                db.add(
                    ExchangeRate(
                        base_currency=row.base_currency,
                        target_currency=row.target_currency,
                        rate=row.rate,
                        rate_timestamp=row.rate_timestamp,
                        source_name=row.source_name,
                        source_url=row.source_url,
                        is_demo=row.is_demo,
                        import_batch_id=batch.id,
                    )
                )

        # Register dataset inventory entry for lineage
        first = parsed_rows[0]
        ds_name = f"{template_type}:{filename}:{str(batch.id)[:8]}"
        raw_license = getattr(first, "license", None) or "Imported CSV"
        license_truncated = raw_license[:120] if raw_license else "Imported CSV"
        db.add(
            DatasetInventory(
                name=ds_name,
                dataset_type=template_type,
                source_url=getattr(first, "source_url", None),
                license=license_truncated,
                region=getattr(first, "region", "Global"),
                currency=getattr(first, "currency", getattr(first, "base_currency", "INR")),
                collection_date=getattr(first, "collection_date", date.today()),
                record_count=valid_rows,
                columns=columns,
                target_variable=template_type,
                unit=getattr(first, "unit", "rate"),
                missing_values_count=invalid_rows,
                data_quality_status="clean",
                verification_status=getattr(first, "verification_status", "verified"),
                is_demo=getattr(first, "is_demo", False),
                raw_file_path=str(stored_path),
            )
        )

    record_audit_log(
        db,
        action="admin.csv_import",
        resource_type="import_batch",
        resource_id=str(batch.id),
        organization_id=organization_id,
        user_id=user_id,
        details={
            "template_type": template_type,
            "dry_run": dry_run,
            "status": status,
            "valid_rows": valid_rows,
            "invalid_rows": invalid_rows,
        },
    )
    db.commit()
    db.refresh(batch)
    return batch


def rollback_import_batch(
    db: Session,
    *,
    batch: ImportBatch,
    user_id: uuid.UUID,
) -> ImportBatch:
    """Roll back all committed rows created by a specific CSV import batch."""
    if batch.status != "committed":
        raise ValueError(f"Only committed batches can be rolled back (current status: {batch.status})")

    db.execute(delete(RegionalRate).where(RegionalRate.import_batch_id == batch.id))
    db.execute(delete(ExchangeRate).where(ExchangeRate.import_batch_id == batch.id))
    db.execute(delete(CloudPricing).where(CloudPricing.import_batch_id == batch.id))
    db.execute(delete(LlmApiPricing).where(LlmApiPricing.import_batch_id == batch.id))

    batch.status = "rolled_back"
    record_audit_log(
        db,
        action="admin.csv_import_rollback",
        resource_type="import_batch",
        resource_id=str(batch.id),
        organization_id=batch.organization_id,
        user_id=user_id,
        details={"template_type": batch.template_type, "filename": batch.original_filename},
    )
    db.commit()
    db.refresh(batch)
    return batch
