import csv
import io
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import httpx

from app.collectors.http import CollectorPolicyError, OfficialSourceClient

AZURE_API_URL = "https://prices.azure.com/api/retail/prices"
AZURE_DOCS_URL = "https://learn.microsoft.com/en-us/rest/api/cost-management/retail-prices/azure-retail-prices"
AZURE_TERMS = (
    "Microsoft documents this unauthenticated Retail Prices API and states that USD is its "
    "service-pricing currency; non-USD returned prices are budget references. "
    f"Documentation: {AZURE_DOCS_URL}"
)
AZURE_REGIONS = ("centralindia", "southindia")
MAX_PAGES_PER_QUERY = 100
MAX_POSTGRES_SKUS_PER_REGION = 8
CLOUD_FIELDS = (
    "provider",
    "service_name",
    "region",
    "unit",
    "price_per_unit",
    "currency",
    "source_name",
    "source_url",
    "collection_date",
    "effective_date",
    "expires_at",
    "verification_status",
    "license",
    "retrieved_at",
    "is_demo",
)


@dataclass(frozen=True)
class AzureCollectorResult:
    records: list[dict[str, str]]
    row_errors: list[dict[str, str]]
    raw_files: list[Path]
    staging_csv: Path
    retrieved_at: datetime


def _write_staging_csv(path: Path, records: list[dict[str, str]]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=CLOUD_FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(records)
    return path


def _service_filters(region: str) -> list[tuple[str, str]]:
    return [
        (
            "vm",
            f"serviceName eq 'Virtual Machines' and armRegionName eq '{region}' "
            "and armSkuName eq 'Standard_B2s' and priceType eq 'Consumption'",
        ),
        (
            "postgresql",
            f"serviceName eq 'Azure Database for PostgreSQL' and armRegionName eq '{region}' "
            "and priceType eq 'Consumption'",
        ),
        (
            "storage",
            f"serviceName eq 'Storage' and armRegionName eq '{region}' "
            "and priceType eq 'Consumption' and skuName eq 'Hot LRS'",
        ),
        (
            "bandwidth",
            f"serviceName eq 'Bandwidth' and armRegionName eq '{region}' "
            "and priceType eq 'Consumption'",
        ),
    ]


def _is_selected_item(kind: str, item: dict[str, Any]) -> bool:
    service_name = item.get("serviceName")
    meter_name = str(item.get("meterName") or "").lower()
    sku_name = str(item.get("skuName") or "").lower()
    product_name = str(item.get("productName") or "").lower()
    if kind == "vm":
        return (
            service_name == "Virtual Machines"
            and item.get("armSkuName") == "Standard_B2s"
            and "spot" not in sku_name
            and "low priority" not in sku_name
            and "windows" not in product_name
        )
    if kind == "postgresql":
        return (
            service_name == "Azure Database for PostgreSQL"
            and ("vcpu" in meter_name or "vcore" in meter_name)
            and "spot" not in sku_name
            and "reserved" not in sku_name
        )
    if kind == "storage":
        return service_name == "Storage" and "data stored" in meter_name and "hot lrs" in sku_name
    if kind == "bandwidth":
        return service_name == "Bandwidth" and "data transfer out" in meter_name
    return False


def _record_from_item(
    item: dict[str, Any],
    *,
    region: str,
    retrieved_at: datetime,
    source_url: str,
) -> dict[str, str]:
    price = Decimal(str(item["retailPrice"]))
    if not price.is_finite() or price < 0:
        raise ValueError(f"Invalid retailPrice: {item['retailPrice']!r}")
    currency = str(item["currencyCode"]).strip().upper()
    unit = str(item["unitOfMeasure"]).strip()
    if not currency or not unit:
        raise ValueError("Missing currencyCode or unitOfMeasure")
    effective = datetime.fromisoformat(
        str(item["effectiveStartDate"]).replace("Z", "+00:00")
    ).date()
    service = str(item["serviceName"]).strip()
    sku = str(item.get("armSkuName") or item.get("skuName") or "").strip()
    meter = str(item["meterName"]).strip()
    return {
        "provider": "Azure",
        "service_name": f"{service}: {sku or meter} ({meter})",
        "region": region,
        "unit": unit,
        "price_per_unit": format(price, "f"),
        "currency": currency,
        "source_name": "Microsoft Azure Retail Prices API",
        "source_url": source_url,
        "collection_date": retrieved_at.date().isoformat(),
        "effective_date": effective.isoformat(),
        "expires_at": "",
        "verification_status": "verified",
        "license": AZURE_TERMS,
        "retrieved_at": retrieved_at.isoformat(),
        "is_demo": "false",
    }


def collect_azure_retail_prices(
    *,
    output_directory: Path,
    transport: httpx.BaseTransport | None = None,
    sleep_fn=None,
    retrieved_at: datetime | None = None,
) -> AzureCollectorResult:
    collection_time = retrieved_at or datetime.now(timezone.utc)
    raw_directory = output_directory / "raw"
    staging_path = output_directory / "azure_cloud_pricing_staging.csv"
    kwargs: dict[str, Any] = {
        "allowed_hosts": {"prices.azure.com"},
        "raw_directory": raw_directory,
    }
    if transport is not None:
        kwargs["transport"] = transport
    if sleep_fn is not None:
        kwargs["sleep_fn"] = sleep_fn

    records: list[dict[str, str]] = []
    errors: list[dict[str, str]] = []
    raw_files: list[Path] = []
    for region in AZURE_REGIONS:
        postgres_skus: set[str] = set()
        with OfficialSourceClient(**kwargs) as source:
            for kind, filter_expression in _service_filters(region):
                next_url: str | None = AZURE_API_URL
                params: dict[str, str] | None = {
                    "$filter": filter_expression,
                    "currencyCode": "'USD'",
                    "api-version": "2023-01-01-preview",
                }
                page = 0
                while next_url:
                    page += 1
                    if page > MAX_PAGES_PER_QUERY:
                        errors.append(
                            {
                                "field": f"{region}.{kind}",
                                "error": f"Page limit ({MAX_PAGES_PER_QUERY}) reached; remaining pages skipped",
                            }
                        )
                        break
                    try:
                        body, raw_path = source.get_bytes(
                            next_url,
                            raw_name=f"azure_{region}_{kind}_{page:03d}.json",
                            params=params,
                        )
                    except (CollectorPolicyError, httpx.HTTPError) as exc:
                        errors.append(
                            {
                                "field": f"{region}.{kind}",
                                "error": f"Source request skipped: {type(exc).__name__}: {exc}",
                            }
                        )
                        break
                    raw_files.append(raw_path)
                    params = None
                    try:
                        response = json.loads(body)
                        items = response["Items"]
                        if not isinstance(items, list):
                            raise ValueError("Items is not a JSON array")
                    except (UnicodeDecodeError, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
                        errors.append(
                            {
                                "field": f"{region}.{kind}",
                                "error": f"Malformed Azure API response: {exc}",
                            }
                        )
                        break

                    for item in items:
                        if not isinstance(item, dict) or not _is_selected_item(kind, item):
                            continue
                        sku = str(item.get("armSkuName") or item.get("skuName") or "")
                        if kind == "postgresql" and sku in postgres_skus:
                            continue
                        if kind == "postgresql" and len(postgres_skus) >= MAX_POSTGRES_SKUS_PER_REGION:
                            continue
                        try:
                            record = _record_from_item(
                                item,
                                region=region,
                                retrieved_at=collection_time,
                                source_url=AZURE_API_URL,
                            )
                            records.append(record)
                            if kind == "postgresql":
                                postgres_skus.add(sku)
                        except (KeyError, TypeError, ValueError, InvalidOperation) as exc:
                            errors.append(
                                {
                                    "field": f"{region}.{kind}",
                                    "error": f"Malformed price row skipped: {exc}",
                                }
                            )

                    next_link = response.get("NextPageLink")
                    if next_link:
                        parsed = urlparse(str(next_link))
                        if parsed.scheme != "https" or parsed.hostname != "prices.azure.com":
                            errors.append(
                                {
                                    "field": f"{region}.{kind}",
                                    "error": "Unexpected pagination host; remaining pages skipped",
                                }
                            )
                            break
                    next_url = str(next_link) if next_link else None
    _write_staging_csv(staging_path, records)
    return AzureCollectorResult(
        records=records,
        row_errors=errors,
        raw_files=raw_files,
        staging_csv=staging_path,
        retrieved_at=collection_time,
    )
