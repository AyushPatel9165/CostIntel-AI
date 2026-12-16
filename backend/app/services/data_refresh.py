import xml.etree.ElementTree as ET
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Dict, List
import httpx
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.pricing_data import CloudPricing, ExchangeRate

ECB_URL = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml"
AZURE_URL = "https://prices.azure.com/api/retail/prices"


def refresh_ecb_exchange_rates(db: Session) -> Dict[str, Any]:
    """Fetch latest ECB daily XML exchange rates and persist non-demo ExchangeRate rows."""
    with httpx.Client(timeout=30.0, follow_redirects=True) as client:
        resp = client.get(ECB_URL)
        resp.raise_for_status()

    root = ET.fromstring(resp.text)
    ecb_date = None
    inserted = 0
    for cube in root.iter():
        if cube.attrib.get("time"):
            ecb_date = cube.attrib["time"]
        curr = cube.attrib.get("currency")
        rate = cube.attrib.get("rate")
        if curr in {"USD", "GBP", "INR", "CAD", "AUD"} and rate and ecb_date:
            ts = datetime.fromisoformat(f"{ecb_date}T16:00:00+01:00")
            exists = db.scalar(
                select(ExchangeRate).where(
                    ExchangeRate.base_currency == "EUR",
                    ExchangeRate.target_currency == curr,
                    ExchangeRate.rate_timestamp == ts,
                    ExchangeRate.is_demo.is_(False),
                )
            )
            if exists is None:
                db.add(
                    ExchangeRate(
                        base_currency="EUR",
                        target_currency=curr,
                        rate=Decimal(rate),
                        rate_timestamp=ts,
                        source_name="European Central Bank (ECB) Euro Foreign Exchange Reference Rates",
                        source_url=ECB_URL,
                        is_demo=False,
                    )
                )
                inserted += 1
            else:
                exists.rate = Decimal(rate)
    db.commit()
    return {"ecb_date": ecb_date, "inserted": inserted}


def refresh_cloud_pricing(db: Session) -> Dict[str, Any]:
    """Fetch Azure Retail Prices API compute/storage/bandwidth rows and upsert into CloudPricing."""
    today = date.today()
    queries = [
        (
            "India",
            "centralindia",
            "Compute: Virtual Machines Standard_B2s (centralindia)",
            "serviceName eq 'Virtual Machines' and armRegionName eq 'centralindia' and armSkuName eq 'Standard_B2s' and priceType eq 'Consumption'",
            lambda it: "Spot" not in it.get("skuName", "")
            and "Low Priority" not in it.get("skuName", "")
            and "Windows" not in it.get("productName", ""),
        ),
        (
            "United States",
            "eastus",
            "Compute: Virtual Machines Standard_B2s (eastus)",
            "serviceName eq 'Virtual Machines' and armRegionName eq 'eastus' and armSkuName eq 'Standard_B2s' and priceType eq 'Consumption'",
            lambda it: "Spot" not in it.get("skuName", "")
            and "Low Priority" not in it.get("skuName", "")
            and "Windows" not in it.get("productName", ""),
        ),
        (
            "India",
            "centralindia",
            "Storage: Blob Hot LRS Data Stored (centralindia)",
            "serviceName eq 'Storage' and armRegionName eq 'centralindia' and skuName eq 'Hot LRS' and priceType eq 'Consumption'",
            lambda it: "Data Stored" in it.get("meterName", "") and float(it.get("retailPrice", 0)) > 0,
        ),
        (
            "India",
            "centralindia",
            "Bandwidth: Standard Data Transfer Out (centralindia)",
            "serviceName eq 'Bandwidth' and armRegionName eq 'centralindia' and priceType eq 'Consumption'",
            lambda it: "Data Transfer Out" in it.get("meterName", "") and float(it.get("retailPrice", 0)) > 0,
        ),
    ]
    upserted = 0
    with httpx.Client(timeout=30.0, follow_redirects=True) as client:
        for reg_lbl, _, svc_label, filt, pred in queries:
            resp = client.get(AZURE_URL, params={"$filter": filt})
            resp.raise_for_status()
            items: List[Dict[str, Any]] = resp.json().get("Items", [])
            chosen = next((it for it in items if pred(it)), None)
            if not chosen:
                continue
            existing = db.scalar(
                select(CloudPricing).where(
                    CloudPricing.provider == "Azure",
                    CloudPricing.service_name == svc_label,
                    CloudPricing.region == reg_lbl,
                    CloudPricing.is_demo.is_(False),
                )
            )
            price = Decimal(str(chosen.get("retailPrice")))
            unit = chosen.get("unitOfMeasure", "1 Hour")
            curr = chosen.get("currencyCode", "USD")
            if existing is None:
                db.add(
                    CloudPricing(
                        provider="Azure",
                        service_name=svc_label,
                        region=reg_lbl,
                        unit=unit,
                        price_per_unit=price,
                        currency=curr,
                        source_name="Microsoft Azure Retail Prices API",
                        source_url=AZURE_URL,
                        collection_date=today,
                        effective_date=today,
                        verification_status="verified",
                        is_demo=False,
                    )
                )
            else:
                existing.price_per_unit = price
                existing.collection_date = today
                existing.effective_date = today
            upserted += 1
    db.commit()
    return {"collection_date": str(today), "upserted": upserted}


def get_refresh_status(db: Session) -> Dict[str, Any]:
    fx_latest = db.scalar(
        select(func.max(ExchangeRate.rate_timestamp)).where(ExchangeRate.is_demo.is_(False))
    )
    fx_count = db.scalar(
        select(func.count()).select_from(ExchangeRate).where(ExchangeRate.is_demo.is_(False))
    )
    cp_latest = db.scalar(
        select(func.max(CloudPricing.collection_date)).where(CloudPricing.is_demo.is_(False))
    )
    cp_count = db.scalar(
        select(func.count()).select_from(CloudPricing).where(CloudPricing.is_demo.is_(False))
    )
    return {
        "exchange_rates_last_updated": fx_latest.isoformat() if fx_latest else None,
        "exchange_rates_count": fx_count or 0,
        "cloud_pricing_last_updated": str(cp_latest) if cp_latest else None,
        "cloud_pricing_count": cp_count or 0,
    }
