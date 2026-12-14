"""Authentication, session revocation, profile management, and multi-user isolation tests."""

from datetime import date

from backend.app.database import create_db_engine, get_db
from backend.app.main import app
from backend.tests.conftest import register_and_get_headers
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker


def test_register_login_profile_password_and_logout(client: TestClient):
    # Register
    reg = client.post(
        "/api/auth/register",
        json={"name": "Aarav", "email": "aarav@test.com", "password": "Password1", "currency_symbol": "₹"},
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Duplicate registration rejected
    dup = client.post(
        "/api/auth/register",
        json={"name": "Aarav", "email": "aarav@test.com", "password": "Password1"},
    )
    assert dup.status_code == 409

    # /me returns authenticated user
    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == "aarav@test.com"

    # Profile update
    prof = client.put(
        "/api/auth/profile",
        headers=headers,
        json={"name": "Aarav S.", "currency_symbol": "$"},
    )
    assert prof.status_code == 200
    assert prof.json()["name"] == "Aarav S."
    assert prof.json()["currency_symbol"] == "$"

    # Password change
    pw = client.put(
        "/api/auth/password",
        headers=headers,
        json={"current_password": "Password1", "new_password": "NewPassword2"},
    )
    assert pw.status_code == 200

    # Logout revokes Bearer token
    out = client.post("/api/auth/logout", headers=headers)
    assert out.status_code == 200
    after_out = client.get("/api/auth/me", headers=headers)
    assert after_out.status_code == 401

    # Old password fails, new password succeeds
    bad_login = client.post("/api/auth/login", json={"email": "aarav@test.com", "password": "Password1"})
    assert bad_login.status_code == 401

    good_login = client.post("/api/auth/login", json={"email": "aarav@test.com", "password": "NewPassword2"})
    assert good_login.status_code == 200


def test_unauthorized_access_blocked(client: TestClient):
    for method, path in [
        ("GET", "/api/auth/me"),
        ("GET", "/api/transactions"),
        ("GET", "/api/budgets"),
        ("GET", "/api/savings"),
        ("GET", "/api/dashboard/summary"),
        ("GET", "/api/chat/history"),
    ]:
        res = client.request(method, path)
        assert res.status_code == 401


def test_multi_user_isolation(client: TestClient):
    headers_a, _ = register_and_get_headers(client, name="User A", email="a@test.com")
    headers_b, _ = register_and_get_headers(client, name="User B", email="b@test.com")

    tx_a = client.post(
        "/api/transactions",
        headers=headers_a,
        json={
            "type": "expense",
            "amount": 500,
            "category": "Food",
            "description": "User A Lunch",
            "payment_method": "UPI",
            "transaction_date": date.today().isoformat(),
        },
    ).json()

    # User B cannot see, update, or delete User A's transaction
    list_b = client.get("/api/transactions", headers=headers_b).json()
    assert list_b["total"] == 0

    upd_b = client.put(f"/api/transactions/{tx_a['id']}", headers=headers_b, json={"amount": 100})
    assert upd_b.status_code == 404

    del_b = client.delete(f"/api/transactions/{tx_a['id']}", headers=headers_b)
    assert del_b.status_code == 404


def test_persistence_across_app_restart(db_path):
    engine1 = create_db_engine(f"sqlite:///{db_path}")
    from backend.app.database import Base

    Base.metadata.create_all(bind=engine1)
    Session1 = sessionmaker(autocommit=False, autoflush=False, bind=engine1)

    def override1():
        db = Session1()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override1
    with TestClient(app) as c1:
        headers, _ = register_and_get_headers(c1, email="persist@test.com")
        c1.post(
            "/api/transactions",
            headers=headers,
            json={
                "type": "income",
                "amount": 25000,
                "category": "Salary",
                "description": "Persisted Salary",
                "payment_method": "Bank Transfer",
                "transaction_date": date.today().isoformat(),
            },
        )
    engine1.dispose()

    # Simulate restart with fresh engine and sessionmaker pointing to same DB file
    engine2 = create_db_engine(f"sqlite:///{db_path}")
    Session2 = sessionmaker(autocommit=False, autoflush=False, bind=engine2)

    def override2():
        db = Session2()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override2
    with TestClient(app) as c2:
        login = c2.post("/api/auth/login", json={"email": "persist@test.com", "password": "Secret123"})
        assert login.status_code == 200
        h2 = {"Authorization": f"Bearer {login.json()['access_token']}"}
        txs = c2.get("/api/transactions", headers=h2).json()
        assert txs["total"] == 1
        assert txs["items"][0]["description"] == "Persisted Salary"
    app.dependency_overrides.clear()
    engine2.dispose()
