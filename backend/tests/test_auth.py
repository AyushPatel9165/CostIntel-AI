from fastapi.testclient import TestClient


def test_health_check(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "connected"}


def test_register_and_login_flow(client: TestClient) -> None:
    register_payload = {
        "email": "founder@acme.in",
        "password": "StrongPassword123!",
        "full_name": "Aarav Sharma",
        "organization_name": "Acme India",
        "country": "India",
        "city": "Bengaluru",
    }
    reg_res = client.post("/api/v1/auth/register", json=register_payload)
    assert reg_res.status_code == 201
    reg_data = reg_res.json()
    assert reg_data["access_token"]
    assert reg_data["user"]["email"] == "founder@acme.in"
    assert reg_data["user"]["role"] == "owner"
    assert reg_data["organization"]["name"] == "Acme India"

    # Duplicate email must return 409
    dup_res = client.post("/api/v1/auth/register", json=register_payload)
    assert dup_res.status_code == 409

    # Wrong password must return 401
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "founder@acme.in", "password": "WrongPassword!"},
    )
    assert bad_login.status_code == 401

    # Valid login returns JWT
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "founder@acme.in", "password": "StrongPassword123!"},
    )
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]

    # Cookie-authenticated /auth/me succeeds and returns csrf_token
    me_cookie = client.get("/api/v1/auth/me")
    assert me_cookie.status_code == 200
    assert me_cookie.json()["csrf_token"]

    # Clearing cookies without Bearer token must return 401
    client.cookies.clear()
    me_unauth = client.get("/api/v1/auth/me")
    assert me_unauth.status_code == 401

    # Bearer fallback also succeeds
    me_res = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_res.status_code == 200
    assert me_res.json()["user"]["email"] == "founder@acme.in"
    assert me_res.json()["organization"]["city"] == "Bengaluru"
