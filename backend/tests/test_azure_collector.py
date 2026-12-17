from datetime import datetime, timezone
from pathlib import Path

import httpx

from app.collectors.azure import collect_azure_retail_prices


def test_azure_collector_paginates_limits_regions_and_skips_bad_rows(tmp_path: Path) -> None:
    requested: list[str] = []
    first_vm_page = {
        "Items": [
            {
                "serviceName": "Virtual Machines",
                "armRegionName": "centralindia",
                "armSkuName": "Standard_B2s",
                "skuName": "B2s",
                "productName": "Linux",
                "meterName": "B2s",
                "retailPrice": 0.041,
                "currencyCode": "USD",
                "unitOfMeasure": "1 Hour",
                "effectiveStartDate": "2026-01-01T00:00:00Z",
            }
        ],
        "NextPageLink": "https://prices.azure.com/api/retail/prices?page=2",
    }

    def handler(request: httpx.Request) -> httpx.Response:
        requested.append(str(request.url))
        if request.url.path == "/robots.txt":
            return httpx.Response(404, request=request)
        if request.url.params.get("page") == "2":
            body = {
                "Items": [
                    {
                        "serviceName": "Virtual Machines",
                        "armRegionName": "centralindia",
                        "armSkuName": "Standard_B2s",
                        "skuName": "B2s",
                        "productName": "Linux",
                        "meterName": "B2s",
                        "retailPrice": "not-a-price",
                        "currencyCode": "USD",
                        "unitOfMeasure": "1 Hour",
                        "effectiveStartDate": "2026-01-01T00:00:00Z",
                    }
                ]
            }
        elif (
            "centralindia" in request.url.params.get("$filter", "")
            and "Virtual Machines" in request.url.params.get("$filter", "")
        ):
            body = first_vm_page
        else:
            body = {"Items": []}
        return httpx.Response(200, json=body, request=request)

    result = collect_azure_retail_prices(
        output_directory=tmp_path / "azure-run",
        transport=httpx.MockTransport(handler),
        sleep_fn=lambda _: None,
        retrieved_at=datetime(2026, 12, 17, 8, 30, tzinfo=timezone.utc),
    )

    assert len(result.records) == 1
    assert result.records[0]["region"] == "centralindia"
    assert result.records[0]["price_per_unit"] == "0.041"
    assert result.records[0]["license"].startswith("Microsoft documents")
    assert len(result.raw_files) == 9
    assert any("row skipped" in error["error"] for error in result.row_errors)
    assert any(
        "armRegionName eq 'southindia'" in (httpx.URL(url).params.get("$filter") or "")
        for url in requested
    )
    assert any("page=2" in url for url in requested)
    assert all(url.startswith("https://prices.azure.com/") for url in requested)
