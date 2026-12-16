from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.costing.seed import ensure_phase2_seed_data


def _register(client: TestClient, email: str, org_name: str) -> dict:
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword123!",
            "full_name": "Owner",
            "organization_name": org_name,
            "country": "India",
            "city": "Bengaluru",
        },
    )
    assert res.status_code == 201
    return res.json()


def test_refresh_ecb_and_cloud_and_status_endpoint(
    client: TestClient, db_session: Session, monkeypatch
) -> None:
    ensure_phase2_seed_data(db_session)
    owner = _register(client, "refresh@orga.in", "Refresh Org")
    headers = {"Authorization": f"Bearer {owner['access_token']}"}

    ecb_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<gesmes:Envelope xmlns:gesmes="http://www.gesmes.org/xml/2002-08-01" '
        'xmlns="http://www.ecb.int/vocabulary/2002-08-01/eurofxref">'
        '<Cube><Cube time="2026-12-16">'
        '<Cube currency="USD" rate="1.0800"/>'
        '<Cube currency="INR" rate="98.5000"/>'
        "</Cube></Cube></gesmes:Envelope>"
    )

    class FakeResp:
        def __init__(self, text: str = "", json_data: dict | None = None) -> None:
            self.text = text
            self._json = json_data or {}

        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return self._json

    class FakeClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args) -> None:
            return None

        def get(self, url: str, params: dict | None = None) -> FakeResp:
            if "ecb.europa.eu" in url:
                return FakeResp(text=ecb_xml)
            return FakeResp(
                json_data={
                    "Items": [
                        {
                            "skuName": "Standard_B2s",
                            "productName": "Virtual Machines Bs Series",
                            "meterName": "B2s Data Stored Data Transfer Out",
                            "retailPrice": 0.05,
                            "unitOfMeasure": "1 Hour",
                            "currencyCode": "USD",
                        }
                    ]
                }
            )

    monkeypatch.setattr("app.services.data_refresh.httpx.Client", FakeClient)

    r1 = client.post("/api/v1/admin/refresh/exchange-rates", headers=headers)
    assert r1.status_code == 200
    assert r1.json()["ecb_date"] == "2026-12-16"

    r2 = client.post("/api/v1/admin/refresh/cloud-pricing", headers=headers)
    assert r2.status_code == 200
    assert r2.json()["upserted"] >= 1

    st = client.get("/api/v1/admin/refresh-status", headers=headers)
    assert st.status_code == 200
    body = st.json()
    assert body["exchange_rates_last_updated"] is not None
    assert body["cloud_pricing_last_updated"] is not None
    assert body["exchange_rates_count"] >= 2
    assert body["cloud_pricing_count"] >= 1
