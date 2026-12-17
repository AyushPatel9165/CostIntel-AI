import csv
import io
import re
import uuid
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, ValidationError, field_validator
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.company import (
    Company,
    CompanyPortfolio,
    CompanyReview,
    CompanyService,
)
from app.models.pricing_data import ImportBatch
from app.services.audit import record_audit_log
from app.services.csv_import import UPLOAD_DIR, _safe_filename

PROVENANCE_STATUSES = {"verified", "self_reported", "third_party", "estimated", "unavailable"}
COMPANY_TEMPLATES = {"companies", "company_services", "company_portfolio", "company_reviews"}


def _slugify(name: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "company"
    return f"{base[:120]}-{uuid.uuid4().hex[:6]}"


class CompanyCsvRow(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    official_website: Optional[str] = None
    country: str = Field(min_length=2, max_length=100)
    city: Optional[str] = None
    company_category: str = Field(min_length=2, max_length=120)
    industry_focus: str = ""
    technology_specialization: str = ""
    public_team_size: Optional[str] = None
    years_experience: Optional[int] = Field(default=None, ge=0, le=200)
    delivery_model: Optional[str] = None
    support_model: Optional[str] = None
    source_url: str = Field(min_length=4, max_length=500)
    retrieved_at: date
    provenance_status: str
    is_demo: bool = False

    @field_validator("provenance_status")
    @classmethod
    def _prov(cls, v: str) -> str:
        s = v.strip().lower()
        if s not in PROVENANCE_STATUSES:
            raise ValueError(f"Invalid provenance_status '{s}'")
        return s


class CompanyServiceCsvRow(BaseModel):
    company_name: str = Field(min_length=2, max_length=255)
    service_name: str = Field(min_length=2, max_length=200)
    category: str = Field(min_length=2, max_length=120)
    description: Optional[str] = None
    source_url: str = Field(min_length=4, max_length=500)
    retrieved_at: date
    provenance_status: str

    @field_validator("provenance_status")
    @classmethod
    def _prov(cls, v: str) -> str:
        s = v.strip().lower()
        if s not in PROVENANCE_STATUSES:
            raise ValueError(f"Invalid provenance_status '{s}'")
        return s


class CompanyPortfolioCsvRow(BaseModel):
    company_name: str = Field(min_length=2, max_length=255)
    title: str = Field(min_length=2, max_length=255)
    item_type: str = Field(default="portfolio", pattern="^(portfolio|case_study)$")
    industry: Optional[str] = None
    technologies: str = ""
    summary: Optional[str] = None
    source_url: str = Field(min_length=4, max_length=500)
    retrieved_at: date
    provenance_status: str

    @field_validator("provenance_status")
    @classmethod
    def _prov(cls, v: str) -> str:
        s = v.strip().lower()
        if s not in PROVENANCE_STATUSES:
            raise ValueError(f"Invalid provenance_status '{s}'")
        return s


class CompanyReviewCsvRow(BaseModel):
    company_name: str = Field(min_length=2, max_length=255)
    platform: str = Field(min_length=2, max_length=100)
    rating: Decimal = Field(ge=0, le=5)
    review_count: int = Field(ge=1)
    review_date: date
    source_url: str = Field(min_length=4, max_length=500)
    retrieved_at: date
    credibility_note: Optional[str] = None
    provenance_status: str

    @field_validator("provenance_status")
    @classmethod
    def _prov(cls, v: str) -> str:
        s = v.strip().lower()
        if s not in PROVENANCE_STATUSES:
            raise ValueError(f"Invalid provenance_status '{s}'")
        return s


TEMPLATE_MODELS = {
    "companies": CompanyCsvRow,
    "company_services": CompanyServiceCsvRow,
    "company_portfolio": CompanyPortfolioCsvRow,
    "company_reviews": CompanyReviewCsvRow,
}


def process_company_csv_import(
    db: Session,
    *,
    template_type: str,
    filename: str,
    raw_bytes: bytes,
    organization_id: uuid.UUID,
    user_id: uuid.UUID,
    dry_run: bool = False,
) -> ImportBatch:
    if template_type not in COMPANY_TEMPLATES:
        raise ValueError(f"Unsupported company CSV template '{template_type}'")

    batch_id = uuid.uuid4()
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    stored_path = UPLOAD_DIR / f"{batch_id}_{_safe_filename(filename)}"
    stored_path.write_bytes(raw_bytes)

    reader = csv.DictReader(io.StringIO(raw_bytes.decode("utf-8-sig")))
    row_model = TEMPLATE_MODELS[template_type]
    companies_by_name = {c.name.lower(): c for c in db.scalars(select(Company)).all()}

    parsed_rows: List[BaseModel] = []
    row_errors: List[Dict[str, Any]] = []
    total_rows = 0

    for idx, raw_row in enumerate(reader, start=2):
        total_rows += 1
        cleaned = {k.strip(): (v.strip() if isinstance(v, str) else v) for k, v in raw_row.items() if k}
        if cleaned.get("years_experience") == "":
            cleaned["years_experience"] = None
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
                row_errors.append(
                    {"row_number": idx, "field": ".".join(str(x) for x in err["loc"]), "error": err["msg"]}
                )
            continue

        if template_type != "companies":
            cname = validated.company_name.lower()  # type: ignore[attr-defined]
            if cname not in companies_by_name:
                row_errors.append(
                    {
                        "row_number": idx,
                        "field": "company_name",
                        "error": f"Company '{validated.company_name}' not found",  # type: ignore[attr-defined]
                    }
                )
                continue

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
        for row in parsed_rows:
            if template_type == "companies":
                assert isinstance(row, CompanyCsvRow)
                c = Company(
                    name=row.name,
                    slug=_slugify(row.name),
                    official_website=row.official_website,
                    headquarters=f"{row.city}, {row.country}" if row.city else row.country,
                    country=row.country,
                    city=row.city,
                    company_category=row.company_category,
                    industry_focus=[s.strip() for s in row.industry_focus.split(";") if s.strip()],
                    technology_specialization=[
                        s.strip() for s in row.technology_specialization.split(";") if s.strip()
                    ],
                    public_team_size=row.public_team_size,
                    years_experience=row.years_experience,
                    delivery_model=row.delivery_model,
                    support_model=row.support_model,
                    source_urls=[row.source_url],
                    field_provenance={
                        "profile": {
                            "status": row.provenance_status,
                            "source_url": row.source_url,
                            "retrieved_at": str(row.retrieved_at),
                        }
                    },
                    verification_status=row.provenance_status,
                    last_verified_at=row.retrieved_at if row.provenance_status == "verified" else None,
                    is_demo=row.is_demo,
                    import_batch_id=batch.id,
                )
                db.add(c)
                companies_by_name[c.name.lower()] = c
            elif template_type == "company_services":
                assert isinstance(row, CompanyServiceCsvRow)
                comp = companies_by_name[row.company_name.lower()]
                db.add(
                    CompanyService(
                        company_id=comp.id,
                        service_name=row.service_name,
                        category=row.category,
                        description=row.description,
                        provenance_status=row.provenance_status,
                        source_url=row.source_url,
                        retrieved_at=row.retrieved_at,
                        import_batch_id=batch.id,
                    )
                )
            elif template_type == "company_portfolio":
                assert isinstance(row, CompanyPortfolioCsvRow)
                comp = companies_by_name[row.company_name.lower()]
                db.add(
                    CompanyPortfolio(
                        company_id=comp.id,
                        title=row.title,
                        item_type=row.item_type,
                        industry=row.industry,
                        technologies=[s.strip() for s in row.technologies.split(";") if s.strip()],
                        summary=row.summary,
                        source_url=row.source_url,
                        retrieved_at=row.retrieved_at,
                        provenance_status=row.provenance_status,
                        import_batch_id=batch.id,
                    )
                )
            elif template_type == "company_reviews":
                assert isinstance(row, CompanyReviewCsvRow)
                comp = companies_by_name[row.company_name.lower()]
                db.add(
                    CompanyReview(
                        company_id=comp.id,
                        platform=row.platform,
                        rating=row.rating,
                        review_count=row.review_count,
                        review_date=row.review_date,
                        source_url=row.source_url,
                        retrieved_at=row.retrieved_at,
                        credibility_note=row.credibility_note,
                        provenance_status=row.provenance_status,
                        import_batch_id=batch.id,
                    )
                )

    record_audit_log(
        db,
        action="admin.company_csv_import",
        resource_type="import_batch",
        resource_id=str(batch.id),
        organization_id=organization_id,
        user_id=user_id,
        details={"template_type": template_type, "dry_run": dry_run, "status": status},
    )
    db.commit()
    db.refresh(batch)
    return batch


def rollback_company_import_batch(
    db: Session,
    *,
    batch: ImportBatch,
    user_id: uuid.UUID,
) -> ImportBatch:
    if batch.status != "committed":
        raise ValueError(f"Only committed batches can be rolled back (status: {batch.status})")

    db.execute(delete(CompanyReview).where(CompanyReview.import_batch_id == batch.id))
    db.execute(delete(CompanyPortfolio).where(CompanyPortfolio.import_batch_id == batch.id))
    db.execute(delete(CompanyService).where(CompanyService.import_batch_id == batch.id))
    db.execute(delete(Company).where(Company.import_batch_id == batch.id))

    batch.status = "rolled_back"
    record_audit_log(
        db,
        action="admin.company_csv_rollback",
        resource_type="import_batch",
        resource_id=str(batch.id),
        organization_id=batch.organization_id,
        user_id=user_id,
    )
    db.commit()
    db.refresh(batch)
    return batch
