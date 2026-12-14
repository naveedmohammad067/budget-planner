"""Dashboard summary and chart analytics data accuracy tests."""

from datetime import date

from fastapi.testclient import TestClient

from backend.tests.conftest import register_and_get_headers


def test_dashboard_summary_and_charts(client: TestClient):
    headers, _ = register_and_get_headers(client, email="dash@test.com")
    today = date.today()

    client.post(
        "/api/transactions",
        headers=headers,
        json={
            "type": "income",
            "amount": 40000,
            "category": "Salary",
            "description": "Salary",
            "payment_method": "Bank Transfer",
            "transaction_date": today.isoformat(),
        },
    )
    client.post(
        "/api/transactions",
        headers=headers,
        json={
            "type": "expense",
            "amount": 6000,
            "category": "Rent",
            "description": "Rent",
            "payment_method": "Net Banking",
            "transaction_date": today.isoformat(),
        },
    )
    client.post(
        "/api/transactions",
        headers=headers,
        json={
            "type": "expense",
            "amount": 4000,
            "category": "Food",
            "description": "Groceries",
            "payment_method": "UPI",
            "transaction_date": today.isoformat(),
        },
    )
    client.post(
        "/api/budgets",
        headers=headers,
        json={"category": "Overall", "monthly_limit": 20000, "month": today.month, "year": today.year},
    )
    client.post(
        "/api/savings",
        headers=headers,
        json={
            "goal_name": "Emergency Fund",
            "target_amount": 100000,
            "saved_amount": 25000,
            "target_date": date(today.year + 1, today.month, 1).isoformat(),
        },
    )

    summary = client.get(f"/api/dashboard/summary?month={today.month}&year={today.year}", headers=headers).json()
    assert float(summary["total_income"]) == 40000.0
    assert float(summary["total_expenses"]) == 10000.0
    assert float(summary["available_balance"]) == 30000.0
    assert float(summary["total_savings"]) == 25000.0
    assert summary["budget_utilization_percent"] == 50.0

    breakdown = client.get(f"/api/dashboard/expenses?month={today.month}&year={today.year}", headers=headers).json()
    assert float(breakdown["total_expenses"]) == 10000.0
    assert breakdown["categories"][0]["category"] == "Rent"
    assert breakdown["categories"][0]["percentage"] == 60.0
    assert breakdown["categories"][1]["category"] == "Food"
    assert breakdown["categories"][1]["percentage"] == 40.0

    trends = client.get(f"/api/dashboard/monthly-trends?months=3&month={today.month}&year={today.year}", headers=headers).json()
    assert len(trends["series"]) == 3
    assert float(trends["series"][-1]["income"]) == 40000.0
    assert float(trends["series"][-1]["expense"]) == 10000.0
    assert float(trends["series"][-1]["net_savings"]) == 30000.0
