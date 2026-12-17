"""Orchestrates policy-checked official data collectors into staging CSV -> dry-run/commit."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.collectors.aws import collect_aws_ap_south_1_pricing
from app.collectors.azure import collect_azure_retail_prices
from app.collectors.exchange_rates import collect_ecb_exchange_rates
from app.collectors.gcp import collect_gcp_pricing
from app.collectors.llm_pricing import collect_llm_official_pages
from app.models.audit_log import AuditLog
from app.services.audit import record_audit_log
from app.services.csv_import import process_csv_import

DATA_ROOT = Path(__file__).resolve().parent.parent.parent / "data"
RAW_DIR = DATA_ROOT / "raw_collectors"
STAGING_DIR = DATA_ROOT / "staging"

COLLECTOR_NAMES = (
    "ecb_exchange_rates",
    "azure_retail_prices",
    "aws_price_list",
    "gcp_billing",
    "llm_pricing",
)


def get_collector_statuses(db: Session) -> List[Dict[str, Any]]:
    """Return latest run metadata per official collector from AuditLog."""
    logs = db.scalars(
        select(AuditLog)
        .where(AuditLog.action == "admin.collector_run")
        .order_by(AuditLog.created_at.desc())
        .limit(100)
    ).all()

    latest_by_name: Dict[str, AuditLog] = {}
    for row in logs:
        name = str((row.details or {}).get("collector") or "")
        if name and name not in latest_by_name:
            latest_by_name[name] = row

    items: List[Dict[str, Any]] = []
    for name in COLLECTOR_NAMES:
        log = latest_by_name.get(name)
        details = log.details if (log and isinstance(log.details, dict)) else {}
        items.append(
            {
                "collector": name,
                "last_run_at": log.created_at.isoformat() if log else None,
                "status": details.get("status", "never_run"),
                "dry_run": details.get("dry_run", True),
                "rows_imported": details.get("rows_imported", 0),
                "rows_failed": details.get("rows_failed", 0),
                "skipped_reason": details.get("skipped_reason"),
                "staging_csv": details.get("staging_csv"),
            }
        )
    return items


def run_collector(
    db: Session,
    *,
    collector_name: str,
    dry_run: bool = True,
    organization_id: uuid.UUID,
    user_id: uuid.UUID,
    request: Optional[Request] = None,
) -> Dict[str, Any]:
    """Run a single official collector, stage CSV, import via Phase 4 pipeline, and audit."""
    if collector_name not in COLLECTOR_NAMES:
        raise ValueError(f"Unsupported collector '{collector_name}'")

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    STAGING_DIR.mkdir(parents=True, exist_ok=True)

    rows_imported = 0
    rows_failed = 0
    batch_id: Optional[str] = None
    staging_csv: Optional[str] = None
    skipped_reason: Optional[str] = None
    status_label = "completed"

    if collector_name == "ecb_exchange_rates":
        res = collect_ecb_exchange_rates(
            raw_directory=RAW_DIR / "ecb",
            staging_csv=STAGING_DIR / "ecb_exchange_rates.csv",
        )
        staging_csv = str(res.staging_csv)
        rows_failed = len(res.row_errors)
        if res.records:
            batch = process_csv_import(
                db,
                template_type="exchange_rates",
                filename=res.staging_csv.name,
                raw_bytes=res.staging_csv.read_bytes(),
                organization_id=organization_id,
                user_id=user_id,
                dry_run=dry_run,
            )
            rows_imported = batch.valid_rows
            rows_failed += batch.invalid_rows
            batch_id = str(batch.id)
    elif collector_name == "azure_retail_prices":
        res = collect_azure_retail_prices(
            raw_directory=RAW_DIR / "azure",
            staging_csv=STAGING_DIR / "azure_india_cloud.csv",
        )
        staging_csv = str(res.staging_csv)
        rows_failed = len(res.row_errors)
        if res.records:
            batch = process_csv_import(
                db,
                template_type="cloud_pricing",
                filename=res.staging_csv.name,
                raw_bytes=res.staging_csv.read_bytes(),
                organization_id=organization_id,
                user_id=user_id,
                dry_run=dry_run,
            )
            rows_imported = batch.valid_rows
            rows_failed += batch.invalid_rows
            batch_id = str(batch.id)
    elif collector_name == "aws_price_list":
        res = collect_aws_ap_south_1_pricing(
            raw_directory=RAW_DIR / "aws",
            staging_csv=STAGING_DIR / "aws_ap_south_1_cloud.csv",
        )
        staging_csv = str(res.staging_csv)
        rows_failed = len(res.row_errors)
        if res.records:
            batch = process_csv_import(
                db,
                template_type="cloud_pricing",
                filename=res.staging_csv.name,
                raw_bytes=res.staging_csv.read_bytes(),
                organization_id=organization_id,
                user_id=user_id,
                dry_run=dry_run,
            )
            rows_imported = batch.valid_rows
            rows_failed += batch.invalid_rows
            batch_id = str(batch.id)
    elif collector_name == "gcp_billing":
        res = collect_gcp_pricing()
        status_label = res.status
        skipped_reason = res.reason
    elif collector_name == "llm_pricing":
        res = collect_llm_official_pages(raw_directory=RAW_DIR / "llm")
        status_label = res.status
        staging_csv = str(res.template_path)
        if res.skipped_sources:
            skipped_reason = "; ".join(res.skipped_sources)

    summary = {
        "collector": collector_name,
        "status": status_label,
        "dry_run": dry_run,
        "rows_imported": rows_imported,
        "rows_failed": rows_failed,
        "skipped_reason": skipped_reason,
        "staging_csv": staging_csv,
        "batch_id": batch_id,
        "ran_at": datetime.now(timezone.utc).isoformat(),
    }
    record_audit_log(
        db,
        action="admin.collector_run",
        resource_type="data_collector",
        resource_id=collector_name,
        organization_id=organization_id,
        user_id=user_id,
        details=summary,
        request=request,
    )
    db.commit()
    return summary
