"""Monthly budget management and live utilization calculation service."""

from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.app.core.exceptions import ConflictError, NotFoundError
from backend.app.models.budget import Budget
from backend.app.models.transaction import Transaction
from backend.app.schemas.budget import BudgetCreate, BudgetOverviewResponse, BudgetResponse, BudgetUpdate


def _month_bounds(month: int, year: int) -> tuple[date, date]:
    start = date(year, month, 1)
    end = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
    return start, end


def get_monthly_expense_map(db: Session, user_id: int, month: int, year: int) -> tuple[Decimal, dict[str, Decimal]]:
    """Compute total and per-category expenses for a user in a given month/year."""
    start, end = _month_bounds(month, year)
    rows = db.execute(
        select(Transaction.category, func.coalesce(func.sum(Transaction.amount), 0))
        .where(
            Transaction.user_id == user_id,
            Transaction.type == "expense",
            Transaction.transaction_date >= start,
            Transaction.transaction_date < end,
        )
        .group_by(Transaction.category)
    ).all()

    by_category: dict[str, Decimal] = {}
    total_spent = Decimal("0.00")
    for cat, amt in rows:
        dec_amt = Decimal(str(amt)).quantize(Decimal("0.01"))
        by_category[cat] = dec_amt
        total_spent += dec_amt
    return total_spent.quantize(Decimal("0.01")), by_category


def enrich_budget(budget: Budget, total_spent: Decimal, by_category: dict[str, Decimal]) -> BudgetResponse:
    """Attach dynamic spent, remaining, utilization percentage, and alert status."""
    spent = total_spent if budget.category == "Overall" else by_category.get(budget.category, Decimal("0.00"))
    limit = Decimal(str(budget.monthly_limit)).quantize(Decimal("0.01"))
    remaining = (limit - spent).quantize(Decimal("0.01"))
    utilization = round(float((spent / limit) * Decimal("100")), 1) if limit > 0 else 0.0

    if utilization >= 100.0:
        status = "exceeded"
        alert = f"{budget.category} budget exceeded ({utilization:.1f}% used)."
    elif utilization >= 80.0:
        status = "warning"
        alert = f"{budget.category} budget is approaching its limit ({utilization:.1f}% used)."
    else:
        status = "ok"
        alert = None

    return BudgetResponse(
        id=budget.id,
        category=budget.category,
        monthly_limit=limit,
        month=budget.month,
        year=budget.year,
        spent=spent,
        remaining=remaining,
        utilization_percent=utilization,
        status=status,
        alert_message=alert,
    )


def get_budget_overview(db: Session, user_id: int, month: int, year: int) -> BudgetOverviewResponse:
    """Return overall and category budgets with calculated monthly spending."""
    budgets = list(
        db.scalars(
            select(Budget)
            .where(Budget.user_id == user_id, Budget.month == month, Budget.year == year)
            .order_by(Budget.category.asc())
        ).all()
    )
    total_spent, by_category = get_monthly_expense_map(db, user_id, month, year)

    overall_budget: BudgetResponse | None = None
    category_budgets: list[BudgetResponse] = []
    alerts: list[str] = []
    allocated_categories = Decimal("0.00")

    for b in budgets:
        enriched = enrich_budget(b, total_spent, by_category)
        if enriched.alert_message:
            alerts.append(enriched.alert_message)
        if b.category == "Overall":
            overall_budget = enriched
        else:
            category_budgets.append(enriched)
            allocated_categories += enriched.monthly_limit

    return BudgetOverviewResponse(
        month=month,
        year=year,
        overall_budget=overall_budget,
        category_budgets=category_budgets,
        total_allocated_categories=allocated_categories.quantize(Decimal("0.01")),
        total_spent_this_month=total_spent,
        alerts=alerts,
    )


def create_budget(db: Session, user_id: int, payload: BudgetCreate) -> BudgetResponse:
    """Create a monthly budget if not already defined for that category and period."""
    existing = db.scalar(
        select(Budget).where(
            Budget.user_id == user_id,
            Budget.category == payload.category,
            Budget.month == payload.month,
            Budget.year == payload.year,
        )
    )
    if existing is not None:
        raise ConflictError(
            f"A budget for '{payload.category}' in {payload.month:02d}/{payload.year} already exists"
        )

    budget = Budget(
        user_id=user_id,
        category=payload.category,
        monthly_limit=payload.monthly_limit,
        month=payload.month,
        year=payload.year,
    )
    db.add(budget)
    db.commit()
    db.refresh(budget)

    total_spent, by_category = get_monthly_expense_map(db, user_id, budget.month, budget.year)
    return enrich_budget(budget, total_spent, by_category)


def get_user_budget(db: Session, user_id: int, budget_id: int) -> Budget:
    """Fetch a budget ensuring ownership."""
    budget = db.scalar(select(Budget).where(Budget.id == budget_id, Budget.user_id == user_id))
    if budget is None:
        raise NotFoundError("Budget not found")
    return budget


def update_budget(db: Session, user_id: int, budget_id: int, payload: BudgetUpdate) -> BudgetResponse:
    """Update an owned budget and check uniqueness."""
    budget = get_user_budget(db, user_id, budget_id)
    updates = payload.model_dump(exclude_unset=True)

    new_cat = updates.get("category", budget.category)
    new_month = updates.get("month", budget.month)
    new_year = updates.get("year", budget.year)

    duplicate = db.scalar(
        select(Budget).where(
            Budget.user_id == user_id,
            Budget.category == new_cat,
            Budget.month == new_month,
            Budget.year == new_year,
            Budget.id != budget_id,
        )
    )
    if duplicate is not None:
        raise ConflictError(f"A budget for '{new_cat}' in {new_month:02d}/{new_year} already exists")

    for field, value in updates.items():
        setattr(budget, field, value)
    db.commit()
    db.refresh(budget)

    total_spent, by_category = get_monthly_expense_map(db, user_id, budget.month, budget.year)
    return enrich_budget(budget, total_spent, by_category)


def delete_budget(db: Session, user_id: int, budget_id: int) -> None:
    """Delete an owned budget."""
    budget = get_user_budget(db, user_id, budget_id)
    db.delete(budget)
    db.commit()
