"""Income and expense transaction CRUD, filtering, sorting, pagination, and validation tests."""

from datetime import date, timedelta

from fastapi.testclient import TestClient

from backend.tests.conftest import register_and_get_headers


def test_income_and_expense_crud_and_filters(client: TestClient):
    headers, _ = register_and_get_headers(client, email="tx@test.com")
    today = date.today()

    # Create income
    inc = client.post(
        "/api/transactions",
        headers=headers,
        json={
            "type": "income",
            "amount": 50000,
            "category": "Salary",
            "description": "Monthly Salary",
            "payment_method": "Bank Transfer",
            "transaction_date": today.isoformat(),
        },
    )
    assert inc.status_code == 201
    inc_id = inc.json()["id"]

    # Create expenses
    e1 = client.post(
        "/api/transactions",
        headers=headers,
        json={
            "type": "expense",
            "amount": 1200,
            "category": "Food",
            "description": "Grocery Market",
            "payment_method": "UPI",
            "transaction_date": today.isoformat(),
        },
    )
    e2 = client.post(
        "/api/transactions",
        headers=headers,
        json={
            "type": "expense",
            "amount": 3500,
            "category": "Shopping",
            "description": "Running Shoes",
            "payment_method": "Credit Card",
            "transaction_date": (today - timedelta(days=2)).isoformat(),
        },
    )
    assert e1.status_code == 201 and e2.status_code == 201

    # Search filter
    search_res = client.get("/api/transactions?search=Grocery", headers=headers).json()
    assert search_res["total"] == 1
    assert search_res["items"][0]["category"] == "Food"

    # Sort by amount desc
    sorted_exp = client.get("/api/transactions?type=expense&sort_by=amount&sort_order=desc", headers=headers).json()
    assert float(sorted_exp["items"][0]["amount"]) == 3500.0

    # Edit income
    upd = client.put(f"/api/transactions/{inc_id}", headers=headers, json={"amount": 52000})
    assert upd.status_code == 200
    assert float(upd.json()["amount"]) == 52000.0

    # Pagination
    pag = client.get("/api/transactions?page=1&page_size=2", headers=headers).json()
    assert pag["total"] == 3
    assert len(pag["items"]) == 2
    assert pag["total_pages"] == 2

    # Delete expense
    deleted = client.delete(f"/api/transactions/{e1.json()['id']}", headers=headers)
    assert deleted.status_code == 200
    after = client.get("/api/transactions", headers=headers).json()
    assert after["total"] == 2


def test_transaction_validation_rejects_bad_amounts_and_dates(client: TestClient):
    headers, _ = register_and_get_headers(client, email="val@test.com")

    bad_amt = client.post(
        "/api/transactions",
        headers=headers,
        json={
            "type": "expense",
            "amount": -50,
            "category": "Food",
            "description": "Negative test",
            "payment_method": "Cash",
            "transaction_date": date.today().isoformat(),
        },
    )
    assert bad_amt.status_code == 422

    bad_date = client.post(
        "/api/transactions",
        headers=headers,
        json={
            "type": "expense",
            "amount": 100,
            "category": "Food",
            "description": "Ancient date",
            "payment_method": "Cash",
            "transaction_date": "1995-01-01",
        },
    )
    assert bad_date.status_code == 422
