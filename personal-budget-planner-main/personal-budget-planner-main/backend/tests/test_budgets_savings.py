"""Budget calculation reactivity and savings goal math tests."""

from datetime import date, timedelta

from fastapi.testclient import TestClient

from backend.tests.conftest import register_and_get_headers


def test_budget_utilization_updates_with_transactions(client: TestClient):
    headers, _ = register_and_get_headers(client, email="budget@test.com")
    today = date.today()

    # Create Food budget of 5000
    b_food = client.post(
        "/api/budgets",
        headers=headers,
        json={"category": "Food", "monthly_limit": 5000, "month": today.month, "year": today.year},
    )
    assert b_food.status_code == 201
    assert float(b_food.json()["remaining"]) == 5000.0

    # Duplicate budget rejected
    dup = client.post(
        "/api/budgets",
        headers=headers,
        json={"category": "Food", "monthly_limit": 6000, "month": today.month, "year": today.year},
    )
    assert dup.status_code == 409

    # Add 4200 Food expense -> 84% warning alert
    tx = client.post(
        "/api/transactions",
        headers=headers,
        json={
            "type": "expense",
            "amount": 4200,
            "category": "Food",
            "description": "Monthly Groceries",
            "payment_method": "UPI",
            "transaction_date": today.isoformat(),
        },
    ).json()

    overview = client.get(f"/api/budgets?month={today.month}&year={today.year}", headers=headers).json()
    food_b = overview["category_budgets"][0]
    assert float(food_b["spent"]) == 4200.0
    assert float(food_b["remaining"]) == 800.0
    assert food_b["utilization_percent"] == 84.0
    assert food_b["status"] == "warning"
    assert len(overview["alerts"]) == 1

    # Edit expense to 5500 -> exceeded
    client.put(f"/api/transactions/{tx['id']}", headers=headers, json={"amount": 5500})
    overview2 = client.get(f"/api/budgets?month={today.month}&year={today.year}", headers=headers).json()
    assert overview2["category_budgets"][0]["status"] == "exceeded"
    assert float(overview2["category_budgets"][0]["remaining"]) == -500.0

    # Delete expense -> back to 0% ok
    client.delete(f"/api/transactions/{tx['id']}", headers=headers)
    overview3 = client.get(f"/api/budgets?month={today.month}&year={today.year}", headers=headers).json()
    assert float(overview3["category_budgets"][0]["spent"]) == 0.0
    assert overview3["category_budgets"][0]["status"] == "ok"


def test_savings_goals_and_contributions(client: TestClient):
    headers, _ = register_and_get_headers(client, email="savings@test.com")
    target_date = date.today() + timedelta(days=120)

    goal = client.post(
        "/api/savings",
        headers=headers,
        json={
            "goal_name": "Buy a Laptop",
            "target_amount": 50000,
            "saved_amount": 10000,
            "target_date": target_date.isoformat(),
            "description": "Dev machine",
        },
    )
    assert goal.status_code == 201
    goal_data = goal.json()
    goal_id = goal_data["id"]
    assert float(goal_data["remaining_amount"]) == 40000.0
    assert goal_data["completion_percent"] == 20.0
    assert float(goal_data["required_monthly_savings"]) > 0

    # Add contribution
    contrib = client.post(
        f"/api/savings/{goal_id}/contributions",
        headers=headers,
        json={"amount": 15000, "contribution_date": date.today().isoformat(), "note": "Bonus"},
    )
    assert contrib.status_code == 201
    updated = contrib.json()
    assert float(updated["saved_amount"]) == 25000.0
    assert float(updated["remaining_amount"]) == 25000.0
    assert updated["completion_percent"] == 50.0

    history = client.get(f"/api/savings/{goal_id}/contributions", headers=headers).json()
    assert len(history) == 1
    assert history[0]["note"] == "Bonus"
