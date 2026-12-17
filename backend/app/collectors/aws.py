"""Policy-checked AWS Price List collector (ap-south-1, selected core services only)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

import httpx

from app.collectors.azure import _write_staging_csv
from app.collectors.http import OfficialSourceClient

AWS_PRICING_HOST = "pricing.us-east-1.amazonaws.com"
AWS_REGION_CODE = "ap-south-1"
AWS_SERVICES = {
    "AmazonEC2": f"https://{AWS_PRICING_HOST}/offers/v1.0/aws/AmazonEC2/current/{AWS_REGION_CODE}/index.json",
    "AmazonRDS": f"https://{AWS_PRICING_HOST}/offers/v1.0/aws/AmazonRDS/current/{AWS_REGION_CODE}/index.json",
    "AmazonS3": f"https://{AWS_PRICING_HOST}/offers/v1.0/aws/AmazonS3/current/{AWS_REGION_CODE}/index.json",
}
AWS_LICENSE_NOTE = (
    "AWS Price List Bulk API (public offer index for ap-south-1); verify current offer terms at "
    "https://aws.amazon.com/service-terms/"
)
MAX_SKUS_PER_SERVICE = 8


@dataclass(frozen=True)
class AwsCollectorResult:
    records: list[dict[str, str]]
    row_errors: list[dict[str, str]]
    raw_files: list[Path]
    staging_csv: Path
    retrieved_at: datetime


def parse_aws_offer_json(
    payload: bytes,
    *,
    service_code: str,
    retrieved_at: datetime,
    source_url: str,
    max_skus: int = MAX_SKUS_PER_SERVICE,
) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    """Filter AWS Price List offer JSON to ap-south-1 OnDemand USD rows."""
    try:
        data = json.loads(payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        return [], [{"field": "json", "error": f"AWS JSON parse failed ({service_code}): {exc}"}]

    products = data.get("products") or {}
    ondemand = (data.get("terms") or {}).get("OnDemand") or {}
    eff_date = retrieved_at.date().isoformat()
    records: list[dict[str, str]] = []
    errors: list[dict[str, str]] = []

    for sku, prod in products.items():
        if len(records) >= max_skus:
            break
        attrs = prod.get("attributes") or {}
        if attrs.get("regionCode") and attrs.get("regionCode") != AWS_REGION_CODE:
            continue
        sku_terms = ondemand.get(sku) or {}
        for offer in sku_terms.values():
            price_dims = offer.get("priceDimensions") or {}
            for dim in price_dims.values():
                usd_raw = (dim.get("pricePerUnit") or {}).get("USD")
                if usd_raw is None:
                    continue
                try:
                    price = Decimal(str(usd_raw))
                except InvalidOperation:
                    errors.append({"field": "price_per_unit", "error": f"Invalid USD price '{usd_raw}' for {sku}"})
                    continue
                if price < 0:
                    continue
                unit = str(dim.get("unit") or "Hrs")[:60]
                desc = str(attrs.get("instanceType") or attrs.get("volumeApiName") or prod.get("productFamily") or sku)
                records.append(
                    {
                        "provider": "AWS",
                        "service_name": f"{service_code} ({desc})"[:150],
                        "region": "India",
                        "unit": unit,
                        "price_per_unit": str(price),
                        "currency": "USD",
                        "source_name": f"AWS Price List API ({AWS_REGION_CODE})",
                        "source_url": source_url,
                        "collection_date": eff_date,
                        "effective_date": eff_date,
                        "expires_at": "",
                        "verification_status": "verified",
                        "license": AWS_LICENSE_NOTE,
                        "retrieved_at": retrieved_at.isoformat(),
                        "is_demo": "false",
                    }
                )
                break
            break

    return records, errors


def collect_aws_ap_south_1_pricing(
    *,
    raw_directory: Path,
    staging_csv: Path,
    services: dict[str, str] | None = None,
    transport: httpx.BaseTransport | None = None,
) -> AwsCollectorResult:
    retrieved_at = datetime.now(timezone.utc)
    all_records: list[dict[str, str]] = []
    all_errors: list[dict[str, str]] = []
    raw_files: list[Path] = []
    target_services = services or AWS_SERVICES

    with OfficialSourceClient(
        allowed_hosts={AWS_PRICING_HOST},
        raw_directory=raw_directory,
        transport=transport,
    ) as client:
        for svc_code, url in target_services.items():
            payload, raw_path = client.get_bytes(url, raw_name=f"aws_{svc_code.lower()}.json")
            raw_files.append(raw_path)
            recs, errs = parse_aws_offer_json(
                payload,
                service_code=svc_code,
                retrieved_at=retrieved_at,
                source_url=url,
            )
            all_records.extend(recs)
            all_errors.extend(errs)

    csv_path = _write_staging_csv(staging_csv, all_records)
    return AwsCollectorResult(
        records=all_records,
        row_errors=all_errors,
        raw_files=raw_files,
        staging_csv=csv_path,
        retrieved_at=retrieved_at,
    )
