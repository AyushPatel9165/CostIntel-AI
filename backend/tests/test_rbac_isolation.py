from fastapi.testclient import TestClient


def _register_org(client: TestClient, email: str, org_name: str) -> dict:
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword123!",
            "full_name": "Test Owner",
            "organization_name": org_name,
            "country": "India",
            "city": "Pune",
        },
    )
    assert res.status_code == 201
    return res.json()


def test_rbac_and_audit_logs(client: TestClient) -> None:
    org_data = _register_org(client, "owner@org1.com", "Org One")
    owner_headers = {"Authorization": f"Bearer {org_data['access_token']}"}

    # Owner creates a viewer user
    viewer_res = client.post(
        "/api/v1/organizations/users",
        headers=owner_headers,
        json={
            "email": "viewer@org1.com",
            "password": "ViewerPassword123!",
            "full_name": "Read Only Viewer",
            "role": "viewer",
        },
    )
    assert viewer_res.status_code == 201

    viewer_login = client.post(
        "/api/v1/auth/login",
        json={"email": "viewer@org1.com", "password": "ViewerPassword123!"},
    )
    viewer_headers = {"Authorization": f"Bearer {viewer_login.json()['access_token']}"}

    # Viewer cannot list org users or audit logs or create projects
    assert client.get("/api/v1/organizations/users", headers=viewer_headers).status_code == 403
    assert client.get("/api/v1/audit-logs", headers=viewer_headers).status_code == 403
    assert (
        client.post(
            "/api/v1/projects",
            headers=viewer_headers,
            json={"name": "Blocked Project"},
        ).status_code
        == 403
    )

    # Owner can view audit logs
    logs_res = client.get("/api/v1/audit-logs", headers=owner_headers)
    assert logs_res.status_code == 200
    actions = [entry["action"] for entry in logs_res.json()]
    assert "auth.register" in actions
    assert "organization.user_created" in actions


def test_organization_data_isolation(client: TestClient) -> None:
    org_a = _register_org(client, "owner@orga.com", "Org Alpha")
    org_b = _register_org(client, "owner@orgb.com", "Org Beta")

    headers_a = {"Authorization": f"Bearer {org_a['access_token']}"}
    headers_b = {"Authorization": f"Bearer {org_b['access_token']}"}

    # Org A creates a project
    proj_res = client.post(
        "/api/v1/projects",
        headers=headers_a,
        json={
            "name": "Confidential AI Platform",
            "category": "AI/ML Development",
            "target_country": "India",
            "target_city": "Bengaluru",
            "currency": "INR",
        },
    )
    assert proj_res.status_code == 201
    project_id = proj_res.json()["id"]

    # Org B cannot list or fetch Org A's project
    list_b = client.get("/api/v1/projects", headers=headers_b)
    assert list_b.status_code == 200
    assert list_b.json() == []

    get_b = client.get(f"/api/v1/projects/{project_id}", headers=headers_b)
    assert get_b.status_code == 404

    # Org B cannot modify Org A's user role
    org_a_user_id = org_a["user"]["id"]
    patch_b = client.patch(
        f"/api/v1/organizations/users/{org_a_user_id}/role",
        headers=headers_b,
        json={"role": "viewer"},
    )
    assert patch_b.status_code == 404
