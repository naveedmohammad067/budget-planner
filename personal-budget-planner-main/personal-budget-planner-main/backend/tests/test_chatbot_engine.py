"""Budget Buddy financial context, purchase affordability engine, and LLM integration tests."""

from datetime import date, timedelta

from fastapi.testclient import TestClient

from backend.app.services import llm_service
from backend.tests.conftest import register_and_get_headers


def test_purchase_affordability_tiers_and_unconfigured_transparency(client: TestClient, monkeypatch):
    # Ensure no LLM key leaks from environment during deterministic test
    monkeypatch.setattr(llm_service.get_settings(), "llm_api_key", "")

    headers, _ = register_and_get_headers(client, email="buddy@test.com")
    today = date.today()

    # Monthly income 20,000, expense 10,000 -> 10,000 available balance
    client.post(
        "/api/transactions",
        headers=headers,
        json={
            "type": "income",
            "amount": 20000,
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
            "amount": 10000,
            "category": "Rent",
            "description": "Rent",
            "payment_method": "Net Banking",
            "transaction_date": today.isoformat(),
        },
    )
    client.post(
        "/api/budgets",
        headers=headers,
        json={"category": "Overall", "monthly_limit": 15000, "month": today.month, "year": today.year},
    )

    # Affordable purchase: headphones worth ₹3,000
    res1 = client.post(
        "/api/chat",
        headers=headers,
        json={"message": "I have ₹10,000 remaining. Should I purchase headphones worth ₹3,000?"},
    )
    assert res1.status_code == 200
    d1 = res1.json()
    assert d1["used_llm"] is False
    assert d1["llm_status"] == "unconfigured"
    assert d1["purchase_evaluation"]["detected"] is True
    assert float(d1["purchase_evaluation"]["purchase_amount"]) == 3000.0
    assert float(d1["purchase_evaluation"]["estimated_balance_after_purchase"]) == 7000.0
    assert d1["purchase_evaluation"]["recommendation_tier"] == "Affordable within the current budget"

    # Purchase exceeding available balance -> Not recommended
    res2 = client.post(
        "/api/chat",
        headers=headers,
        json={"message": "Should I buy a phone worth ₹15,000?"},
    )
    assert res2.status_code == 200
    d2 = res2.json()
    assert float(d2["purchase_evaluation"]["estimated_balance_after_purchase"]) == -5000.0
    assert d2["purchase_evaluation"]["recommendation_tier"] == "Not recommended based on current commitments"

    # Chat history persisted & clearable
    hist = client.get("/api/chat/history", headers=headers).json()
    assert len(hist) == 2

    cleared = client.delete("/api/chat/history", headers=headers)
    assert cleared.status_code == 200
    assert client.get("/api/chat/history", headers=headers).json() == []


def test_chatbot_passes_verified_context_to_llm(client: TestClient, monkeypatch):
    captured = {}

    async def fake_gemini(system_prompt: str, history_turns, user_message: str) -> str:
        captured["system_prompt"] = system_prompt
        captured["user_message"] = user_message
        return "Based on your verified ₹12,500.00 balance, purchasing ₹3,000.00 headphones is affordable."

    settings = llm_service.get_settings()
    monkeypatch.setattr(settings, "llm_api_key", "test-key-not-real")
    monkeypatch.setattr(settings, "llm_provider", "gemini")
    monkeypatch.setattr(llm_service, "_call_gemini_api", fake_gemini)

    headers, _ = register_and_get_headers(client, email="llm@test.com")
    today = date.today()
    client.post(
        "/api/transactions",
        headers=headers,
        json={
            "type": "income",
            "amount": 12500,
            "category": "Freelancing",
            "description": "Design Gig",
            "payment_method": "UPI",
            "transaction_date": today.isoformat(),
        },
    )
    client.post(
        "/api/savings",
        headers=headers,
        json={
            "goal_name": "Emergency Fund",
            "target_amount": 50000,
            "saved_amount": 5000,
            "target_date": (today + timedelta(days=180)).isoformat(),
        },
    )

    resp = client.post(
        "/api/chat",
        headers=headers,
        json={"message": "Should I purchase headphones worth ₹3,000?"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["used_llm"] is True
    assert data["llm_status"] == "connected:gemini"
    assert "12500.00" in captured["system_prompt"]
    assert "Emergency Fund" in captured["system_prompt"]
    assert "Affordable within the current budget" in captured["system_prompt"]
