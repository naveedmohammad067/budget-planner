"""Python financial calculation engine and purchase affordability analyzer.

Designed modularly so future machine learning forecasting or anomaly-detection
models can consume `build_financial_context_snapshot` without altering API layers.
"""

from datetime import date
from decimal import Decimal
import re

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.app.models.transaction import Transaction
from backend.app.models.user import User
from backend.app.schemas.budget import BudgetResponse
from backend.app.schemas.chat import PurchaseEvaluation
from backend.app.schemas.dashboard import (
    CategorySpendItem,
    DashboardSummaryResponse,
    ExpenseBreakdownResponse,
    MonthlyComparisonPoint,
    MonthlyTrendsResponse,
)
from backend.app.schemas.transaction import TransactionResponse
from backend.app.services.budget_service import get_budget_overview, get_monthly_expense_map
from backend.app.services.savings_service import list_savings_goals

MONTH_NAMES = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")

PURCHASE_INTENT_KEYWORDS = (
    "should i buy",
    "should i purchase",
    "can i afford",
    "afford to buy",
    "worth ",
    "buy a ",
    "buy an ",
    "buy ",
    "purchase ",
    "spend ",
    "get a ",
)

CATEGORY_KEYWORD_MAP = {
    "Food": ("food", "dinner", "lunch", "restaurant", "coffee", "groceries", "meal", "pizza", "snack"),
    "Transportation": ("uber", "cab", "bus", "train", "metro", "fuel", "petrol", "bike", "car", "commute"),
    "Shopping": ("headphone", "headphones", "laptop", "phone", "watch", "shoes", "clothes", "shirt", "jacket", "bag", "tv", "monitor", "tablet", "earbuds", "gadget"),
    "Education": ("course", "book", "books", "tuition", "class", "certification", "exam", "study"),
    "Entertainment": ("movie", "game", "gaming", "concert", "netflix", "spotify", "playstation", "ticket"),
    "Healthcare": ("medicine", "doctor", "hospital", "dental", "therapy", "health", "checkup"),
    "Rent": ("rent", "lease", "apartment"),
    "Bills and utilities": ("bill", "electricity", "internet", "wifi", "water", "recharge", "utility"),
    "Travel": ("flight", "trip", "hotel", "vacation", "travel", "resort", "airfare"),
}


def _month_bounds(month: int, year: int) -> tuple[date, date]:
    start = date(year, month, 1)
    end = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
    return start, end


def _shift_month(year: int, month: int, delta: int) -> tuple[int, int]:
    total_months = year * 12 + (month - 1) + delta
    new_year = total_months // 12
    new_month = (total_months % 12) + 1
    return new_year, new_month


def get_monthly_totals(db: Session, user_id: int, month: int, year: int) -> tuple[Decimal, Decimal]:
    """Return (total_income, total_expenses) for a specific user and month/year."""
    start, end = _month_bounds(month, year)
    rows = db.execute(
        select(Transaction.type, func.coalesce(func.sum(Transaction.amount), 0))
        .where(
            Transaction.user_id == user_id,
            Transaction.transaction_date >= start,
            Transaction.transaction_date < end,
        )
        .group_by(Transaction.type)
    ).all()

    income = Decimal("0.00")
    expense = Decimal("0.00")
    for tx_type, total in rows:
        dec = Decimal(str(total)).quantize(Decimal("0.01"))
        if tx_type == "income":
            income = dec
        elif tx_type == "expense":
            expense = dec
    return income, expense


def get_cumulative_balance(db: Session, user_id: int) -> Decimal:
    """Return all-time recorded income minus all-time recorded expenses up to today."""
    rows = db.execute(
        select(Transaction.type, func.coalesce(func.sum(Transaction.amount), 0))
        .where(Transaction.user_id == user_id, Transaction.transaction_date <= date.today())
        .group_by(Transaction.type)
    ).all()
    income = Decimal("0.00")
    expense = Decimal("0.00")
    for tx_type, total in rows:
        dec = Decimal(str(total)).quantize(Decimal("0.01"))
        if tx_type == "income":
            income = dec
        elif tx_type == "expense":
            expense = dec
    return (income - expense).quantize(Decimal("0.01"))


def get_dashboard_summary(db: Session, user: User, month: int, year: int) -> DashboardSummaryResponse:
    """Compute full financial dashboard metrics from the authenticated user's database records."""
    start, end = _month_bounds(month, year)
    total_income, total_expenses = get_monthly_totals(db, user.id, month, year)
    available_balance = (total_income - total_expenses).quantize(Decimal("0.01"))
    cumulative_balance = get_cumulative_balance(db, user.id)

    savings_goals = list_savings_goals(db, user.id)
    total_savings = sum((g.saved_amount for g in savings_goals), Decimal("0.00")).quantize(Decimal("0.01"))
    total_savings_target = sum((g.target_amount for g in savings_goals), Decimal("0.00")).quantize(Decimal("0.01"))
    savings_progress_percent = (
        min(100.0, round(float((total_savings / total_savings_target) * Decimal("100")), 1))
        if total_savings_target > 0
        else 0.0
    )

    budget_overview = get_budget_overview(db, user.id, month, year)
    all_budgets: list[BudgetResponse] = []
    if budget_overview.overall_budget:
        all_budgets.append(budget_overview.overall_budget)
    all_budgets.extend(budget_overview.category_budgets)

    if budget_overview.overall_budget is not None:
        overall_limit = budget_overview.overall_budget.monthly_limit
        budget_util = budget_overview.overall_budget.utilization_percent
        budget_rem = budget_overview.overall_budget.remaining
    elif budget_overview.category_budgets:
        overall_limit = budget_overview.total_allocated_categories
        budget_util = (
            round(float((total_expenses / overall_limit) * Decimal("100")), 1)
            if overall_limit > 0
            else 0.0
        )
        budget_rem = (overall_limit - total_expenses).quantize(Decimal("0.01"))
    else:
        overall_limit = None
        budget_util = None
        budget_rem = None

    recent_txs = list(
        db.scalars(
            select(Transaction)
            .where(
                Transaction.user_id == user.id,
                Transaction.transaction_date >= start,
                Transaction.transaction_date < end,
            )
            .order_by(Transaction.transaction_date.desc(), Transaction.id.desc())
            .limit(8)
        ).all()
    )

    return DashboardSummaryResponse(
        month=month,
        year=year,
        currency_symbol=user.currency_symbol,
        total_income=total_income,
        total_expenses=total_expenses,
        available_balance=available_balance,
        cumulative_balance=cumulative_balance,
        total_savings=total_savings,
        total_savings_target=total_savings_target,
        savings_progress_percent=savings_progress_percent,
        overall_budget_limit=overall_limit,
        budget_utilization_percent=budget_util,
        budget_remaining=budget_rem,
        recent_transactions=[TransactionResponse.model_validate(tx) for tx in recent_txs],
        budgets=all_budgets,
        savings_goals=savings_goals,
    )


def get_expense_breakdown(db: Session, user_id: int, month: int, year: int) -> ExpenseBreakdownResponse:
    """Return category-wise expense totals and percentages for a month."""
    total_expenses, by_category = get_monthly_expense_map(db, user_id, month, year)
    items: list[CategorySpendItem] = []
    for cat, amt in sorted(by_category.items(), key=lambda pair: pair[1], reverse=True):
        pct = round(float((amt / total_expenses) * Decimal("100")), 1) if total_expenses > 0 else 0.0
        items.append(CategorySpendItem(category=cat, amount=amt, percentage=pct))

    return ExpenseBreakdownResponse(
        month=month,
        year=year,
        total_expenses=total_expenses,
        categories=items,
    )


def get_monthly_trends(
    db: Session,
    user_id: int,
    months_count: int = 6,
    end_month: int | None = None,
    end_year: int | None = None,
) -> MonthlyTrendsResponse:
    """Return monthly income, expense, and net savings trends over the trailing N months."""
    today = date.today()
    ref_month = end_month or today.month
    ref_year = end_year or today.year

    points: list[MonthlyComparisonPoint] = []
    for offset in range(-(months_count - 1), 1):
        y, m = _shift_month(ref_year, ref_month, offset)
        inc, exp = get_monthly_totals(db, user_id, m, y)
        net = (inc - exp).quantize(Decimal("0.01"))
        points.append(
            MonthlyComparisonPoint(
                month=m,
                year=y,
                label=f"{MONTH_NAMES[m - 1]} {y}",
                income=inc,
                expense=exp,
                net_savings=net,
            )
        )
    return MonthlyTrendsResponse(months_count=months_count, series=points)


def build_financial_context_snapshot(db: Session, user: User) -> dict:
    """Build verified user-specific financial state for Budget Buddy."""
    today = date.today()
    month, year = today.month, today.year
    summary = get_dashboard_summary(db, user, month, year)
    breakdown = get_expense_breakdown(db, user.id, month, year)
    trends = get_monthly_trends(db, user.id, months_count=3, end_month=month, end_year=year)
    budget_overview = get_budget_overview(db, user.id, month, year)

    upcoming_planned = list(
        db.scalars(
            select(Transaction)
            .where(
                Transaction.user_id == user.id,
                Transaction.type == "expense",
                Transaction.transaction_date > today,
            )
            .order_by(Transaction.transaction_date.asc())
            .limit(10)
        ).all()
    )
    upcoming_planned_total = sum(
        (Decimal(str(tx.amount)) for tx in upcoming_planned), Decimal("0.00")
    ).quantize(Decimal("0.01"))

    recent_all = list(
        db.scalars(
            select(Transaction)
            .where(Transaction.user_id == user.id)
            .order_by(Transaction.transaction_date.desc(), Transaction.id.desc())
            .limit(10)
        ).all()
    )

    monthly_savings_commitment = sum(
        (g.required_monthly_savings for g in summary.savings_goals if not g.is_completed),
        Decimal("0.00"),
    ).quantize(Decimal("0.01"))

    return {
        "user_name": user.name,
        "currency": user.currency_symbol,
        "as_of_date": today.isoformat(),
        "current_month": f"{MONTH_NAMES[month - 1]} {year}",
        "monthly_income": str(summary.total_income),
        "monthly_expenses": str(summary.total_expenses),
        "monthly_available_balance": str(summary.available_balance),
        "cumulative_balance": str(summary.cumulative_balance),
        "total_savings": str(summary.total_savings),
        "total_savings_target": str(summary.total_savings_target),
        "monthly_savings_commitment": str(monthly_savings_commitment),
        "upcoming_planned_expenses_total": str(upcoming_planned_total),
        "upcoming_planned_expenses": [
            {
                "description": tx.description,
                "category": tx.category,
                "amount": str(tx.amount),
                "date": tx.transaction_date.isoformat(),
            }
            for tx in upcoming_planned
        ],
        "expense_breakdown": [
            {"category": item.category, "amount": str(item.amount), "percentage": item.percentage}
            for item in breakdown.categories
        ],
        "budgets": [
            {
                "category": b.category,
                "monthly_limit": str(b.monthly_limit),
                "spent": str(b.spent),
                "remaining": str(b.remaining),
                "utilization_percent": b.utilization_percent,
                "status": b.status,
            }
            for b in (
                ([budget_overview.overall_budget] if budget_overview.overall_budget else [])
                + budget_overview.category_budgets
            )
        ],
        "budget_alerts": budget_overview.alerts,
        "savings_goals": [
            {
                "goal_name": g.goal_name,
                "target_amount": str(g.target_amount),
                "saved_amount": str(g.saved_amount),
                "remaining_amount": str(g.remaining_amount),
                "target_date": g.target_date.isoformat(),
                "completion_percent": g.completion_percent,
                "required_monthly_savings": str(g.required_monthly_savings),
            }
            for g in summary.savings_goals
        ],
        "recent_transactions": [
            {
                "type": tx.type,
                "amount": str(tx.amount),
                "category": tx.category,
                "description": tx.description,
                "date": tx.transaction_date.isoformat(),
            }
            for tx in recent_all
        ],
        "three_month_trend": [
            {"period": p.label, "income": str(p.income), "expense": str(p.expense), "net": str(p.net_savings)}
            for p in trends.series
        ],
    }


def _infer_purchase_category(message_lower: str) -> str | None:
    for category, keywords in CATEGORY_KEYWORD_MAP.items():
        if any(kw in message_lower for kw in keywords):
            return category
    return None


def _extract_purchase_details(message: str) -> tuple[Decimal | None, str | None]:
    """Extract purchase amount and optional item description from a user question."""
    lower = message.lower()
    has_intent = any(kw in lower for kw in PURCHASE_INTENT_KEYWORDS)
    if not has_intent:
        return None, None

    # Prefer explicit purchase-target patterns over earlier balance statements
    target_patterns = [
        r"(?:worth|costing|priced\s+at|for|of)\s*(?:₹|rs\.?|inr|\$|€|£)?\s*([\d,]+(?:\.\d{1,2})?)",
        r"(?:buy|purchase|get|spend)\s+(?:a|an|the)?\s*[a-zA-Z\s]{0,30}?(?:₹|rs\.?|inr|\$|€|£)\s*([\d,]+(?:\.\d{1,2})?)",
    ]
    amount_val: Decimal | None = None
    for pat in target_patterns:
        matches = re.findall(pat, lower)
        if matches:
            raw_num = matches[-1].replace(",", "")
            try:
                candidate = Decimal(raw_num).quantize(Decimal("0.01"))
                if candidate > 0:
                    amount_val = candidate
                    break
            except Exception:
                continue

    if amount_val is None:
        all_nums = re.findall(r"(?:₹|rs\.?|inr|\$|€|£)\s*([\d,]+(?:\.\d{1,2})?)", lower)
        if not all_nums:
            all_nums = re.findall(r"\b(\d[\d,]*(?:\.\d{1,2})?)\b", lower)
        if all_nums:
            raw_num = all_nums[-1].replace(",", "")
            try:
                candidate = Decimal(raw_num).quantize(Decimal("0.01"))
                if candidate > 0:
                    amount_val = candidate
            except Exception:
                amount_val = None

    if amount_val is None:
        return None, None

    item_match = re.search(
        r"(?:buy|purchase|get)\s+(?:a|an|the)?\s*([a-zA-Z0-9\s\-]{2,40}?)(?:\s+(?:worth|for|at|costing|₹|rs|inr|\$)|\?|$)",
        lower,
    )
    item_desc = item_match.group(1).strip() if item_match else None
    return amount_val, item_desc


def evaluate_purchase_question(message: str, context: dict) -> PurchaseEvaluation:
    """Evaluate a 'Should I Buy It?' question strictly against verified DB context."""
    purchase_amount, item_desc = _extract_purchase_details(message)
    if purchase_amount is None:
        return PurchaseEvaluation(detected=False)

    currency = context["currency"]
    monthly_balance = Decimal(context["monthly_available_balance"])
    cumulative_balance = Decimal(context["cumulative_balance"])
    upcoming_planned = Decimal(context["upcoming_planned_expenses_total"])
    savings_commitment = Decimal(context["monthly_savings_commitment"])

    # Use actual monthly available balance when income is recorded this month, else cumulative
    effective_balance = monthly_balance if Decimal(context["monthly_income"]) > 0 else cumulative_balance
    balance_after = (effective_balance - purchase_amount).quantize(Decimal("0.01"))

    budgets = context.get("budgets", [])
    overall_budget = next((b for b in budgets if b["category"] == "Overall"), None)
    inferred_cat = _infer_purchase_category(message.lower())
    cat_budget = next((b for b in budgets if inferred_cat and b["category"] == inferred_cat), None)

    budget_notes: list[str] = []
    budget_exceeded_severely = False
    budget_exceeded_moderately = False

    if overall_budget:
        limit = Decimal(overall_budget["monthly_limit"])
        spent = Decimal(overall_budget["spent"])
        new_spent = spent + purchase_amount
        new_util = float((new_spent / limit) * Decimal("100")) if limit > 0 else 0.0
        new_rem = (limit - new_spent).quantize(Decimal("0.01"))
        budget_notes.append(
            f"Overall monthly budget utilization would rise from {overall_budget['utilization_percent']}% "
            f"to {new_util:.1f}% (remaining: {currency}{new_rem})."
        )
        if new_util > 110.0:
            budget_exceeded_severely = True
        elif new_util > 100.0:
            budget_exceeded_moderately = True

    if cat_budget:
        c_limit = Decimal(cat_budget["monthly_limit"])
        c_spent = Decimal(cat_budget["spent"])
        c_new_spent = c_spent + purchase_amount
        c_new_util = float((c_new_spent / c_limit) * Decimal("100")) if c_limit > 0 else 0.0
        c_new_rem = (c_limit - c_new_spent).quantize(Decimal("0.01"))
        budget_notes.append(
            f"{cat_budget['category']} budget utilization would move from {cat_budget['utilization_percent']}% "
            f"to {c_new_util:.1f}% (remaining: {currency}{c_new_rem})."
        )
        if c_new_util > 100.0:
            budget_exceeded_moderately = True

    if not budget_notes:
        budget_notes.append("No monthly budget limit is currently set for this month or category.")

    total_commitments = (upcoming_planned + savings_commitment).quantize(Decimal("0.01"))
    if balance_after < 0:
        savings_impact = (
            f"Purchase leaves a deficit of {currency}{abs(balance_after)}, preventing coverage of "
            f"{currency}{savings_commitment}/month in active savings goal commitments."
        )
    elif balance_after < total_commitments:
        shortfall = (total_commitments - balance_after).quantize(Decimal("0.01"))
        savings_impact = (
            f"Remaining balance ({currency}{balance_after}) falls {currency}{shortfall} short of your "
            f"combined upcoming expenses ({currency}{upcoming_planned}) and monthly savings commitment ({currency}{savings_commitment})."
        )
    else:
        buffer = (balance_after - total_commitments).quantize(Decimal("0.01"))
        savings_impact = (
            f"You still retain {currency}{buffer} above your upcoming expenses ({currency}{upcoming_planned}) "
            f"and monthly savings goal commitment ({currency}{savings_commitment})."
        )

    # Recommendation tier logic
    if balance_after < 0 or (cumulative_balance < purchase_amount and effective_balance < purchase_amount):
        tier = "Not recommended based on current commitments"
        risk = "high"
    elif budget_exceeded_severely or balance_after < upcoming_planned:
        tier = "Better to postpone the purchase"
        risk = "high"
    elif budget_exceeded_moderately or balance_after < total_commitments:
        tier = "Affordable, but may affect savings"
        risk = "moderate"
    else:
        tier = "Affordable within the current budget"
        risk = "low"

    return PurchaseEvaluation(
        detected=True,
        purchase_amount=purchase_amount,
        item_description=item_desc,
        estimated_balance_after_purchase=balance_after,
        monthly_budget_impact=" ".join(budget_notes),
        savings_goal_impact=savings_impact,
        risk_level=risk,
        recommendation_tier=tier,
    )
