"""Development seed script to populate sample multi-user demo data.

Usage (from project root):
    python -m backend.scripts.seed_db
"""

from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import select

from backend.app.core.security import hash_password
from backend.app.database import Base, SessionLocal, engine
from backend.app.models.budget import Budget
from backend.app.models.savings import SavingsContribution, SavingsGoal
from backend.app.models.transaction import Transaction
from backend.app.models.user import User


def _shift_month(ref: date, months_back: int, day: int = 10) -> date:
    total = ref.year * 12 + (ref.month - 1) - months_back
    y = total // 12
    m = (total % 12) + 1
    safe_day = min(day, 28)
    return date(y, m, safe_day)


def seed_database() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        existing = db.scalar(select(User).where(User.email == "aarav@example.com"))
        if existing is not None:
            print("Seed data already exists (aarav@example.com). Skipping.")
            return

        today = date.today()

        user1 = User(
            name="Aarav Sharma",
            email="aarav@example.com",
            password_hash=hash_password("DemoPass123"),
            currency_symbol="₹",
        )
        user2 = User(
            name="Meera Nair",
            email="meera@example.com",
            password_hash=hash_password("DemoPass123"),
            currency_symbol="₹",
        )
        db.add_all([user1, user2])
        db.flush()

        txs = [
            # Current month & prior 2 months for Aarav
            Transaction(user_id=user1.id, type="income", amount=Decimal("65000.00"), category="Salary", description="Monthly Software Engineer Salary", payment_method="Bank Transfer", transaction_date=_shift_month(today, 0, 1)),
            Transaction(user_id=user1.id, type="income", amount=Decimal("12000.00"), category="Freelancing", description="UI Audit Project", payment_method="UPI", transaction_date=_shift_month(today, 0, 5)),
            Transaction(user_id=user1.id, type="expense", amount=Decimal("18000.00"), category="Rent", description="Apartment Monthly Rent", payment_method="Net Banking", transaction_date=_shift_month(today, 0, 2)),
            Transaction(user_id=user1.id, type="expense", amount=Decimal("4200.00"), category="Food", description="Groceries and Meal Prep", payment_method="UPI", transaction_date=_shift_month(today, 0, 6)),
            Transaction(user_id=user1.id, type="expense", amount=Decimal("2400.00"), category="Bills and utilities", description="Electricity and Fiber Internet", payment_method="Debit Card", transaction_date=_shift_month(today, 0, 7)),
            Transaction(user_id=user1.id, type="expense", amount=Decimal("1850.00"), category="Transportation", description="Metro Pass and Cab Rides", payment_method="UPI", transaction_date=_shift_month(today, 0, 8)),
            Transaction(user_id=user1.id, type="expense", amount=Decimal("3200.00"), category="Entertainment", description="Concert Tickets and Streaming", payment_method="Credit Card", transaction_date=_shift_month(today, 0, 9)),

            Transaction(user_id=user1.id, type="income", amount=Decimal("65000.00"), category="Salary", description="Monthly Salary", payment_method="Bank Transfer", transaction_date=_shift_month(today, 1, 1)),
            Transaction(user_id=user1.id, type="expense", amount=Decimal("18000.00"), category="Rent", description="Apartment Rent", payment_method="Net Banking", transaction_date=_shift_month(today, 1, 2)),
            Transaction(user_id=user1.id, type="expense", amount=Decimal("5100.00"), category="Food", description="Groceries and Dining", payment_method="UPI", transaction_date=_shift_month(today, 1, 12)),
            Transaction(user_id=user1.id, type="expense", amount=Decimal("6500.00"), category="Shopping", description="Winter Jacket & Shoes", payment_method="Credit Card", transaction_date=_shift_month(today, 1, 18)),

            Transaction(user_id=user1.id, type="income", amount=Decimal("65000.00"), category="Salary", description="Monthly Salary", payment_method="Bank Transfer", transaction_date=_shift_month(today, 2, 1)),
            Transaction(user_id=user1.id, type="expense", amount=Decimal("18000.00"), category="Rent", description="Apartment Rent", payment_method="Net Banking", transaction_date=_shift_month(today, 2, 2)),
            Transaction(user_id=user1.id, type="expense", amount=Decimal("4600.00"), category="Food", description="Groceries", payment_method="UPI", transaction_date=_shift_month(today, 2, 14)),

            # Isolated data for Meera
            Transaction(user_id=user2.id, type="income", amount=Decimal("48000.00"), category="Salary", description="Design Lead Salary", payment_method="Bank Transfer", transaction_date=_shift_month(today, 0, 1)),
            Transaction(user_id=user2.id, type="expense", amount=Decimal("14000.00"), category="Rent", description="Studio Rent", payment_method="Net Banking", transaction_date=_shift_month(today, 0, 3)),
        ]
        db.add_all(txs)

        budgets = [
            Budget(user_id=user1.id, category="Overall", monthly_limit=Decimal("45000.00"), month=today.month, year=today.year),
            Budget(user_id=user1.id, category="Food", monthly_limit=Decimal("5000.00"), month=today.month, year=today.year),
            Budget(user_id=user1.id, category="Entertainment", monthly_limit=Decimal("3000.00"), month=today.month, year=today.year),
            Budget(user_id=user1.id, category="Transportation", monthly_limit=Decimal("3500.00"), month=today.month, year=today.year),
            Budget(user_id=user2.id, category="Overall", monthly_limit=Decimal("30000.00"), month=today.month, year=today.year),
        ]
        db.add_all(budgets)

        goal1 = SavingsGoal(
            user_id=user1.id,
            goal_name="Emergency Fund",
            target_amount=Decimal("150000.00"),
            saved_amount=Decimal("60000.00"),
            target_date=today + timedelta(days=240),
            description="6-month living expense safety buffer",
        )
        goal2 = SavingsGoal(
            user_id=user1.id,
            goal_name="Buy a Laptop",
            target_amount=Decimal("85000.00"),
            saved_amount=Decimal("42500.00"),
            target_date=today + timedelta(days=150),
            description="Workstation upgrade for side projects",
        )
        db.add_all([goal1, goal2])
        db.flush()

        db.add_all([
            SavingsContribution(user_id=user1.id, goal_id=goal1.id, amount=Decimal("15000.00"), contribution_date=today - timedelta(days=20), note="Initial reserve transfer"),
            SavingsContribution(user_id=user1.id, goal_id=goal2.id, amount=Decimal("12500.00"), contribution_date=today - timedelta(days=10), note="Freelance bonus allocation"),
        ])

        db.commit()
        print("Seeded sample data successfully:")
        print("  Demo User 1: aarav@example.com / DemoPass123")
        print("  Demo User 2: meera@example.com / DemoPass123")
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
