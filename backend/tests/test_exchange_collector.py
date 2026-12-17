import csv
from datetime import datetime, timezone
from pathlib import Path

import httpx

from app.collectors.exchange_rates import collect_ecb_exchange_rates, parse_ecb_daily_xml

ECB_XML = b"""<?xml version="1.0"?>
<gesmes:Envelope xmlns:gesmes="http://www.gesmes.org/xml/2002-08-01"
 xmlns="http://www.ecb.int/vocabulary/2002-08-01/eurofxref">
 <Cube><Cube time="2026-12-17">
  <Cube currency="USD" rate="1.17"/>
  <Cube currency="GBP" rate="0.87"/>
  <Cube currency="INR" rate="105.2"/>
  <Cube currency="CAD" rate="1.61"/>
  <Cube currency="AUD" rate="1.75"/>
 </Cube></Cube>
</gesmes:Envelope>"""


def test_ecb_parser_skips_currencies_not_published_by_source() -> None:
    retrieved_at = datetime(2026, 12, 17, 8, 30, tzinfo=timezone.utc)

    rows, errors, missing_currencies = parse_ecb_daily_xml(ECB_XML, retrieved_at=retrieved_at)

    assert [row["target_currency"] for row in rows] == ["INR", "USD", "GBP", "EUR", "CAD", "AUD"]
    assert rows[0]["rate"] == "105.2"
    assert rows[3]["rate"] == "1"
    assert rows[0]["retrieved_at"] == "2026-12-17T08:30:00+00:00"
    assert rows[0]["license"].startswith("ECB states reference rates")
    assert any(error["field"] == "AED" for error in errors)
    assert "AED" in missing_currencies


def test_ecb_parse_failure_returns_no_rows() -> None:
    rows, errors, missing_currencies = parse_ecb_daily_xml(
        b"<not valid",
        retrieved_at=datetime.now(timezone.utc),
    )

    assert rows == []
    assert errors[0]["field"] == "xml"
    assert missing_currencies == []


def test_ecb_collector_preserves_raw_response_and_staging_csv(tmp_path: Path) -> None:
    def handler(request):
        if request.url.path == "/robots.txt":
            return httpx.Response(
                200,
                text="User-agent: *\nAllow: /\nCrawl-delay: 2\n",
                request=request,
            )
        return httpx.Response(200, content=ECB_XML, request=request)

    result = collect_ecb_exchange_rates(
        output_directory=tmp_path / "run",
        transport=httpx.MockTransport(handler),
        sleep_fn=lambda _: None,
        retrieved_at=datetime(2026, 12, 17, 8, 30, tzinfo=timezone.utc),
    )

    assert result.records
    assert result.raw_files[0].read_bytes() == ECB_XML
    assert result.staging_csv.exists()
    with result.staging_csv.open(encoding="utf-8-sig", newline="") as stream:
        staged = list(csv.DictReader(stream))
    assert staged == result.records
    assert any(error["field"] == "AED" for error in result.row_errors)
