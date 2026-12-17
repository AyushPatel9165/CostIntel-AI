"""Tests for Step 4 official data collectors, blocklist, robots.txt, and EXAMPLE_ROW rejection."""

from __future__ import annotations

import csv
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

import httpx
import pytest
from sqlalchemy.orm import Session

from app.collectors.aws import (
    AWS_PRICING_HOST,
    AWS_REGION_CODE,
    collect_aws_ap_south_1_pricing,
    parse_aws_offer_file,
    parse_aws_offer_json,
)
from app.collectors.exchange_rates import parse_ecb_daily_xml
from app.collectors.gcp import collect_gcp_pricing
from app.collectors.llm_pricing import (
    LLM_OFFICIAL_SOURCES,
    TEMPLATE_CSV_PATH,
    collect_llm_official_pages,
)
from app.collectors.http import (
    BLOCKED_HOSTS,
    MIN_REQUEST_GAP_SECONDS,
    USER_AGENT,
    CollectorPolicyError,
    OfficialSourceClient,
    RobotsDeniedError,
)
from app.models.organization import Organization
from app.models.user import User, UserRole
from app.services.csv_import import process_csv_import


def test_blocked_hosts_never_requested(tmp_path: Path) -> None:
    calls = 0

    def handler(_request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(200, text="ok")

    transport = httpx.MockTransport(handler)
    with OfficialSourceClient(
        allowed_hosts={"www.ecb.europa.eu"},
        raw_directory=tmp_path,
        transport=transport,
    ) as client:
        for host in (
            "ambitionbox.com",
            "naukri.com",
            "glassdoor.com",
            "indeed.com",
            "linkedin.com",
            "clutch.co",
            "upwork.com",
            "fiverr.com",
            "goodfirms.co",
        ):
            assert host in BLOCKED_HOSTS
            with pytest.raises(CollectorPolicyError, match="Blocked source host"):
                client.get_bytes(f"https://www.{host}/salaries", raw_name="blocked.txt")
    assert calls == 0


def test_robots_txt_disallow_and_user_agent_and_gap(tmp_path: Path) -> None:
    sleeps: list[float] = []
    seen_ua: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_ua.append(request.headers.get("User-Agent", ""))
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nDisallow: /private/\n")
        return httpx.Response(200, text="allowed")

    transport = httpx.MockTransport(handler)
    with OfficialSourceClient(
        allowed_hosts={"example.org"},
        raw_directory=tmp_path,
        transport=transport,
        sleep_fn=sleeps.append,
    ) as client:
        assert "CostIntelAI" in USER_AGENT
        assert MIN_REQUEST_GAP_SECONDS >= 2.0
        with pytest.raises(RobotsDeniedError):
            client.get_bytes("https://example.org/private/rates.json", raw_name="denied.json")
        payload, raw_path = client.get_bytes("https://example.org/public/rates.json", raw_name="ok.json")
        assert payload == b"allowed"
        assert raw_path.exists()

    assert all("CostIntelAI" in ua for ua in seen_ua)
    assert any(s >= 1.5 for s in sleeps)


def test_aws_ap_south_1_parser_filters_region() -> None:
    now = datetime.now(timezone.utc)
    sample = {
        "products": {
            "SKU1": {"productFamily": "Compute Instance", "attributes": {"regionCode": "ap-south-1", "instanceType": "t3.micro"}},
            "SKU2": {"productFamily": "Compute Instance", "attributes": {"regionCode": "us-east-1", "instanceType": "t3.micro"}},
        },
        "terms": {
            "OnDemand": {
                "SKU1": {"OFF1": {"priceDimensions": {"DIM1": {"unit": "Hrs", "pricePerUnit": {"USD": "0.0112"}}}}},
                "SKU2": {"OFF2": {"priceDimensions": {"DIM2": {"unit": "Hrs", "pricePerUnit": {"USD": "0.0104"}}}}},
            }
        },
    }
    records, errs = parse_aws_offer_json(
        json.dumps(sample).encode("utf-8"),
        service_code="AmazonEC2",
        retrieved_at=now,
        source_url="https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonEC2/current/ap-south-1/index.json",
    )
    assert errs == []
    assert len(records) == 1
    assert records[0]["provider"] == "AWS"
    assert records[0]["price_per_unit"] == "0.0112"
    assert records[0]["is_demo"] == "false"


def test_aws_collector_streams_raw_file_and_stages_selected_rows(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    now = datetime.now(timezone.utc)
    sample = {
        "products": {
            "SKU1": {
                "productFamily": "Compute Instance",
                "attributes": {
                    "regionCode": AWS_REGION_CODE,
                    "instanceType": "t3.micro",
                    "operatingSystem": "Linux",
                    "tenancy": "Shared",
                    "preInstalledSw": "NA",
                },
            },
            "SKU2": {
                "productFamily": "Compute Instance",
                "attributes": {"regionCode": "us-east-1", "instanceType": "t3.micro"},
            },
        },
        "terms": {
            "OnDemand": {
                "SKU1": {
                    "OFFER1": {
                        "effectiveDate": "2026-12-17T00:00:00Z",
                        "priceDimensions": {
                            "DIM1": {
                                "unit": "Hrs",
                                "description": "Linux usage",
                                "pricePerUnit": {"USD": "0.0112"},
                            }
                        },
                    }
                }
            }
        },
    }
    payload = json.dumps(sample).encode("utf-8")
    url = f"https://{AWS_PRICING_HOST}/offers/test/ap-south-1/index.json"

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/robots.txt":
            return httpx.Response(404)
        return httpx.Response(200, content=payload)

    monkeypatch.setattr(OfficialSourceClient, "_wait_for_host", lambda *_args, **_kwargs: None)
    result = collect_aws_ap_south_1_pricing(
        raw_directory=tmp_path / "raw",
        staging_csv=tmp_path / "staging" / "aws.csv",
        services={"AmazonEC2": url},
        transport=httpx.MockTransport(handler),
    )

    assert len(result.records) == 1
    assert result.records[0]["price_per_unit"] == "0.0112"
    assert result.records[0]["effective_date"] == "2026-12-17"
    assert result.raw_files[0].read_bytes() == payload
    assert result.staging_csv.exists()
    assert result.row_errors == []


def test_aws_streaming_parse_failure_skips_rows(tmp_path: Path) -> None:
    raw_path = tmp_path / "invalid.json"
    raw_path.write_bytes(b'{"products":')

    records, errors = parse_aws_offer_file(
        raw_path,
        service_code="AmazonEC2",
        retrieved_at=datetime.now(timezone.utc),
        source_url="https://pricing.us-east-1.amazonaws.com/example",
    )

    assert records == []
    assert errors and (
        "streaming parse failed" in errors[0]["error"]
        or "JSON parse failed" in errors[0]["error"]
    )


def test_llm_sources_respect_robots_and_use_unpriced_template(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    requested_paths: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requested_paths.append(f"{request.url.host}{request.url.path}")
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nDisallow: /\n")
        return httpx.Response(200, text="must not be fetched")

    monkeypatch.setattr(OfficialSourceClient, "_wait_for_host", lambda *_args, **_kwargs: None)
    result = collect_llm_official_pages(
        raw_directory=tmp_path / "raw",
        transport=httpx.MockTransport(handler),
    )

    assert result.status == "skipped_use_csv_template"
    assert len(result.skipped_sources) == 3
    assert result.raw_files == []
    assert result.template_path == TEMPLATE_CSV_PATH
    assert TEMPLATE_CSV_PATH.is_file()
    assert set(LLM_OFFICIAL_SOURCES) == {"google", "openai", "anthropic"}
    assert all(path.endswith("robots.txt") for path in requested_paths)
    assert len(requested_paths) == 3

    with TEMPLATE_CSV_PATH.open(encoding="utf-8", newline="") as template_file:
        rows = list(csv.DictReader(template_file))
    assert len(rows) == 3
    assert all(not row["model_name"] for row in rows)
    assert all(not row["input_price_per_1m_tokens"] for row in rows)
    assert all(not row["output_price_per_1m_tokens"] for row in rows)
    assert {row["source_url"] for row in rows} == set(LLM_OFFICIAL_SOURCES.values())


def test_ecb_xml_parser_and_gcp_skip_without_key() -> None:
    xml_bytes = (
        b'<?xml version="1.0" encoding="UTF-8"?>'
        b'<gesmes:Envelope xmlns:gesmes="http://www.gesmes.org/xml/2002-08-01" xmlns="http://www.ecb.int/vocabulary/2002-08-01/eurofxref">'
        b'<Cube><Cube time="2026-12-16">'
        b'<Cube currency="USD" rate="1.05"/><Cube currency="INR" rate="89.50"/>'
        b'<Cube currency="GBP" rate="0.85"/><Cube currency="AED" rate="3.85"/>'
        b'<Cube currency="CAD" rate="1.48"/><Cube currency="AUD" rate="1.65"/>'
        b'</Cube></Cube>'
        b"</gesmes:Envelope>"
    )
    recs, errs, missing = parse_ecb_daily_xml(xml_bytes, retrieved_at=datetime.now(timezone.utc))
    assert errs == []
    assert any(r["target_currency"] == "INR" for r in recs)
    assert "AED" not in missing  # AED is present in this XML

    gcp = collect_gcp_pricing(api_key="")
    assert gcp.status == "skipped"
    assert "GCP_BILLING_API_KEY" in gcp.reason


def test_example_row_placeholder_rejected_in_csv_import(db_session: Session) -> None:
    org = Organization(name="Collector Org", slug=f"col-org-{uuid.uuid4().hex[:6]}")
    db_session.add(org)
    db_session.flush()
    user = User(
        email=f"col-admin-{uuid.uuid4().hex[:6]}@example.com",
        hashed_password="hashed",
        full_name="Collector Admin",
        role=UserRole.ADMIN,
        organization_id=org.id,
        is_active=True,
    )
    db_session.add(user)
    db_session.commit()

    csv_text = (
        "role_code,region,city,rate_type,unit,currency,hourly_rate,source_name,source_url,"
        "collection_date,effective_date,verification_status,license,is_demo\n"
        "EXAMPLE_ROW,India,Bengaluru,agency,hourly,INR,2500,Example Vendor,https://example.com/quote,"
        "2026-12-17,2026-12-17,self_reported,Consented Benchmark,false\n"
    )
    batch = process_csv_import(
        db_session,
        template_type="agency_rates",
        filename="agency_rates.csv",
        raw_bytes=csv_text.encode("utf-8"),
        organization_id=org.id,
        user_id=user.id,
        dry_run=True,
    )
    assert batch.invalid_rows == 1
    assert batch.valid_rows == 0
    assert any("EXAMPLE_ROW" in err["error"] for err in batch.row_errors)


def test_company_templates_exist_and_reject_example_row(db_session: Session) -> None:
    from app.services.company_csv_import import process_company_csv_import

    tpl_dir = Path(__file__).resolve().parent.parent / "data" / "templates"
    for name in (
        "companies.csv",
        "company_services.csv",
        "company_portfolio.csv",
        "historical_project_actuals.csv",
        "vendor_quotations_dataset.csv",
        "README.md",
    ):
        assert (tpl_dir / name).exists(), f"Missing template {name}"

    org = Organization(name="Tpl Org", slug=f"tpl-org-{uuid.uuid4().hex[:6]}")
    db_session.add(org)
    db_session.flush()
    user = User(
        email=f"tpl-admin-{uuid.uuid4().hex[:6]}@example.com",
        hashed_password="hashed",
        full_name="Tpl Admin",
        role=UserRole.ADMIN,
        organization_id=org.id,
        is_active=True,
    )
    db_session.add(user)
    db_session.commit()

    for tpl_type, fname in (
        ("companies", "companies.csv"),
        ("company_services", "company_services.csv"),
        ("company_portfolio", "company_portfolio.csv"),
    ):
        raw = (tpl_dir / fname).read_bytes()
        batch = process_company_csv_import(
            db_session,
            template_type=tpl_type,
            filename=fname,
            raw_bytes=raw,
            organization_id=org.id,
            user_id=user.id,
            dry_run=True,
        )
        assert batch.valid_rows == 0
        assert batch.invalid_rows == 2
        assert all("EXAMPLE_ROW" in err["error"] for err in batch.row_errors)
