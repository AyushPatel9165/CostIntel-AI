"""GCP Cloud Billing Catalog collector (runs only when GCP_BILLING_API_KEY is configured)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path


@dataclass(frozen=True)
class GcpCollectorResult:
    status: str
    reason: str
    records: list[dict[str, str]]
    retrieved_at: datetime


def collect_gcp_pricing(*, api_key: str | None = None) -> GcpCollectorResult:
    """Skip cleanly unless GCP_BILLING_API_KEY is explicitly configured."""
    key = (api_key if api_key is not None else os.environ.get("GCP_BILLING_API_KEY", "")).strip()
    now = datetime.now(timezone.utc)
    if not key:
        return GcpCollectorResult(
            status="skipped",
            reason="GCP_BILLING_API_KEY not configured",
            records=[],
            retrieved_at=now,
        )
    return GcpCollectorResult(
        status="skipped",
        reason="GCP Cloud Billing live fetch requires explicit service SKU allowlist",
        records=[],
        retrieved_at=now,
    )
