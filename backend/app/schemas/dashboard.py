"""Dashboard and analytics schemas."""

from decimal import Decimal

from pydantic import BaseModel

from backend.app.schemas.budget import BudgetResponse
from backend.app.schemas.savings import SavingsGoalResponse
from backend.app.schemas.transaction import TransactionResponse


class CategorySpendItem(BaseModel):
    category: str
    amount: Decimal
    percentage: float


class MonthlyComparisonPoint(BaseModel):
    month: int
    year: int
    label: str
    income: Decimal
    expense: Decimal
    net_savings: Decimal


class DashboardSummaryResponse(BaseModel):
    month: int
    year: int
    currency_symbol: str
    total_income: Decimal
    total_expenses: Decimal
    available_balance: Decimal
    cumulative_balance: Decimal
    total_savings: Decimal
    total_savings_target: Decimal
    savings_progress_percent: float
    overall_budget_limit: Decimal | None
    budget_utilization_percent: float | None
    budget_remaining: Decimal | None
    recent_transactions: list[TransactionResponse]
    budgets: list[BudgetResponse]
    savings_goals: list[SavingsGoalResponse]


class ExpenseBreakdownResponse(BaseModel):
    month: int
    year: int
    total_expenses: Decimal
    categories: list[CategorySpendItem]


class MonthlyTrendsResponse(BaseModel):
    months_count: int
    series: list[MonthlyComparisonPoint]
