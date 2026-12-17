"""Policy-checked AWS Price List collector (ap-south-1, selected core services only)."""

from __future__ import annotations

try:
    import ijson  # type: ignore[import-untyped]
except ImportError:
    ijson = None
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
EC2_INSTANCE_FAMILIES = {"t3", "m6i", "c6i", "t4g", "m7i", "c7i"}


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


def _selected_product(service_code: str, product: dict[str, Any]) -> str | None:
    attrs = product.get("attributes") or {}
    if attrs.get("regionCode") != AWS_REGION_CODE:
        return None

    family = str(product.get("productFamily") or "")
    if service_code == "AmazonEC2":
        if family != "Compute Instance":
            return None
        instance_type = attrs.get("instanceType", "")
        if not any(instance_type.startswith(fam + ".") for fam in EC2_INSTANCE_FAMILIES):
            return None
        if attrs.get("operatingSystem") not in (None, "Linux"):
            return None
        if attrs.get("tenancy") not in (None, "Shared"):
            return None
        if attrs.get("preInstalledSw") not in (None, "NA"):
            return None
        return str(instance_type)

    if service_code == "AmazonRDS":
        engine = str(attrs.get("databaseEngine") or "").casefold()
        if family != "Database Instance" or "postgresql" not in engine:
            return None
        if attrs.get("deploymentOption") not in (None, "Single-AZ"):
            return None
        return str(attrs.get("instanceType") or "PostgreSQL")

    usage_type = str(attrs.get("usagetype") or "")
    if service_code == "AmazonS3" and family == "Storage" and "TimedStorage-ByteHrs" in usage_type:
        return "S3 storage"
    if service_code == "AmazonS3" and family == "Data Transfer" and "DataTransfer-Out-Bytes" in usage_type:
        return "S3 data transfer out"
    return None


def parse_aws_offer_file(
    path: Path,
    *,
    service_code: str,
    retrieved_at: datetime,
    source_url: str,
    max_skus: int = MAX_SKUS_PER_SERVICE,
) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    """Stream an AWS offer file and retain only explicitly selected ap-south-1 products."""
    if ijson is None:
        return parse_aws_offer_json(
            path.read_bytes(),
            service_code=service_code,
            retrieved_at=retrieved_at,
            source_url=source_url,
            max_skus=max_skus,
        )
    errors: list[dict[str, str]] = []
    try:
        selected: dict[str, tuple[dict[str, Any], str]] = {}
        with path.open("rb") as source:
            for sku, product in ijson.kvitems(source, "products"):
                label = _selected_product(service_code, product)
                if label is not None:
                    selected[sku] = (product, label)
                    if len(selected) >= max_skus:
                        break

        if not selected:
            return [], []

        records: list[dict[str, str]] = []
        found_skus: set[str] = set()
        with path.open("rb") as source:
            for sku, sku_offers in ijson.kvitems(source, "terms.OnDemand"):
                if sku not in selected:
                    continue
                _product, label = selected[sku]
                found_skus.add(sku)
                for offer in sku_offers.values():
                    try:
                        effective_date = datetime.fromisoformat(
                            str(offer["effectiveDate"]).replace("Z", "+00:00")
                        ).date().isoformat()
                    except (KeyError, ValueError):
                        errors.append({
                            "field": "effective_date",
                            "error": f"Missing or invalid effective date for {service_code} SKU {sku}",
                        })
                        continue
                    dimensions = offer.get("priceDimensions") or {}
                    for dimension in dimensions.values():
                        usd_raw = (dimension.get("pricePerUnit") or {}).get("USD")
                        if usd_raw is None:
                            continue
                        try:
                            price = Decimal(str(usd_raw))
                        except InvalidOperation:
                            errors.append({
                                "field": "price_per_unit",
                                "error": f"Invalid USD price for {service_code} SKU {sku}",
                            })
                            continue
                        if price < 0:
                            continue
                        unit = str(dimension.get("unit") or "")
                        if not unit:
                            errors.append({
                                "field": "unit",
                                "error": f"Missing price unit for {service_code} SKU {sku}",
                            })
                            continue
                        dimension_label = str(dimension.get("description") or label)
                        records.append({
                            "provider": "AWS",
                            "service_name": f"{service_code} {label}: {dimension_label}"[:150],
                            "region": "India",
                            "unit": unit[:60],
                            "price_per_unit": str(price),
                            "currency": "USD",
                            "source_name": f"AWS Price List API ({AWS_REGION_CODE})",
                            "source_url": source_url,
                            "collection_date": retrieved_at.date().isoformat(),
                            "effective_date": effective_date,
                            "expires_at": "",
                            "verification_status": "verified",
                            "license": AWS_LICENSE_NOTE,
                            "retrieved_at": retrieved_at.isoformat(),
                            "is_demo": "false",
                        })
                if len(found_skus) == len(selected):
                    break

        for sku in selected.keys() - found_skus:
            errors.append({
                "field": "terms",
                "error": f"No OnDemand terms found for selected {service_code} SKU {sku}",
            })
        return records, errors
    except (OSError, Exception) as exc:
        return [], [{"field": "json", "error": f"AWS streaming parse failed ({service_code}): {exc}"}]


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
            raw_path = client.stream_to_file(
                url,
                raw_name=f"aws_{svc_code.lower()}_ap_south_1.json",
            )
            raw_files.append(raw_path)
            recs, errs = parse_aws_offer_file(
                raw_path,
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
