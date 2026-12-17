import csv
import io
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

import httpx

from app.collectors.http import OfficialSourceClient

ECB_URL = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml"
ECB_TERMS = (
    "ECB states reference rates are published for information purposes only and strongly "
    "discourages use for transactions; a separate reuse license was not confirmed. Source "
    "information: https://www.ecb.europa.eu/stats/policy_and_exchange_rates/"
    "euro_reference_exchange_rates/html/index.en.html"
)
TARGET_CURRENCIES = ("INR", "USD", "GBP", "EUR", "AED", "CAD", "AUD")
CSV_FIELDS = (
    "base_currency",
    "target_currency",
    "rate",
    "rate_timestamp",
    "source_name",
    "source_url",
    "license",
    "retrieved_at",
    "region",
    "unit",
    "is_demo",
)


@dataclass(frozen=True)
class ExchangeCollectorResult:
    records: list[dict[str, Any]]
    row_errors: list[dict[str, str]]
    missing_currencies: list[str]
    raw_files: list[Path]
    staging_csv: Path
    retrieved_at: datetime


def parse_ecb_daily_xml(
    payload: bytes,
    *,
    retrieved_at: datetime,
    source_url: str = ECB_URL,
) -> tuple[list[dict[str, str]], list[dict[str, str]], list[str]]:
    try:
        root = ET.fromstring(payload)
    except ET.ParseError as exc:
        return [], [{"field": "xml", "error": f"ECB XML parse failed: {exc}"}], []

    date_value: str | None = None
    rates: dict[str, Decimal] = {}
    errors: list[dict[str, str]] = []
    for cube in root.iter():
        if cube.attrib.get("time"):
            date_value = cube.attrib["time"]
        currency = cube.attrib.get("currency")
        raw_rate = cube.attrib.get("rate")
        if currency and raw_rate:
            try:
                rate = Decimal(raw_rate)
                if rate <= 0 or not rate.is_finite():
                    raise InvalidOperation
                rates[currency] = rate
            except InvalidOperation:
                errors.append({"field": currency, "error": f"Invalid ECB rate: {raw_rate!r}"})

    if date_value is None:
        return [], errors + [{"field": "date", "error": "ECB XML did not contain a daily rate date"}], []
    try:
        datetime.strptime(date_value, "%Y-%m-%d")
    except ValueError:
        return [], errors + [{"field": "date", "error": f"Invalid ECB rate date: {date_value!r}"}], []

    timestamp = retrieved_at.astimezone(timezone.utc).isoformat()
    rows: list[dict[str, str]] = []
    missing_currencies: list[str] = []
    for currency in TARGET_CURRENCIES:
        if currency == "EUR":
            # EUR is the official base of this table; identity conversion is exact.
            rate = Decimal("1")
        elif currency in rates:
            rate = rates[currency]
        else:
            # AED is not published by ECB daily rates; do not invent a rate.
            errors.append({"field": currency, "error": "Currency absent from ECB daily XML; row skipped"})
            missing_currencies.append(currency)
            continue
        rows.append(
            {
                "base_currency": "EUR",
                "target_currency": currency,
                "rate": format(rate, "f"),
                "rate_timestamp": timestamp,
                "source_name": "European Central Bank daily euro reference rates",
                "source_url": source_url,
                "license": ECB_TERMS,
                "retrieved_at": timestamp,
                "region": "Global",
                "unit": f"{currency} per EUR",
                "is_demo": "false",
            }
        )
    return rows, errors, missing_currencies


def write_exchange_staging_csv(path: Path, rows: list[dict[str, str]]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=CSV_FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    return path


def collect_ecb_exchange_rates(
    *,
    output_directory: Path,
    transport: httpx.BaseTransport | None = None,
    sleep_fn=None,
    retrieved_at: datetime | None = None,
) -> ExchangeCollectorResult:
    raw_directory = output_directory / "raw"
    staging_path = output_directory / "exchange_rates_staging.csv"
    kwargs: dict[str, Any] = {
        "allowed_hosts": {"ecb.europa.eu"},
        "raw_directory": raw_directory,
    }
    if transport is not None:
        kwargs["transport"] = transport
    if sleep_fn is not None:
        kwargs["sleep_fn"] = sleep_fn

    with OfficialSourceClient(**kwargs) as source:
        payload, raw_path = source.get_bytes(ECB_URL, raw_name="ecb_eurofxref_daily.xml")

    collection_time = retrieved_at or datetime.now(timezone.utc)
    rows, errors, missing_currencies = parse_ecb_daily_xml(payload, retrieved_at=collection_time)
    write_exchange_staging_csv(staging_path, rows)
    return ExchangeCollectorResult(
        records=rows,
        row_errors=errors,
        missing_currencies=missing_currencies,
        raw_files=[raw_path],
        staging_csv=staging_path,
        retrieved_at=collection_time,
    )
