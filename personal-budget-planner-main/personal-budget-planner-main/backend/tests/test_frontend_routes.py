"""Verify all 12 HTML pages and static asset bundles are served cleanly."""

from fastapi.testclient import TestClient


def test_all_frontend_pages_and_assets_served(client: TestClient):
    pages = [
        "/",
        "/register",
        "/login",
        "/dashboard",
        "/income",
        "/expenses",
        "/budgets",
        "/savings",
        "/transactions",
        "/analytics",
        "/chatbot",
        "/profile",
    ]
    for path in pages:
        res = client.get(path)
        assert res.status_code == 200, f"Expected 200 for {path}, got {res.status_code}"
        assert "<!DOCTYPE html>" in res.text

    for asset in ["/css/theme.css", "/css/layout.css", "/css/components.css", "/js/api.js", "/js/dashboard.js"]:
        res = client.get(asset)
        assert res.status_code == 200, f"Expected 200 for {asset}, got {res.status_code}"

    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
