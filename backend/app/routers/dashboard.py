"""Financial dashboard and analytics API endpoints."""

from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.dependencies import get_current_user
from backend.app.models.user import User
from backend.app.schemas.dashboard import (
    DashboardSummaryResponse,
    ExpenseBreakdownResponse,
    MonthlyTrendsResponse,
)
from backend.app.services import financial_engine

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/summary", response_model=DashboardSummaryResponse)
def get_summary(
    month: int | None = Query(default=None, ge=1, le=12),
    year: int | None = Query(default=None, ge=2000, le=2100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DashboardSummaryResponse:
    today = date.today()
    return financial_engine.get_dashboard_summary(
        db, current_user, month or today.month, year or today.year
    )


@router.get("/expenses", response_model=ExpenseBreakdownResponse)
def get_expenses_breakdown(
    month: int | None = Query(default=None, ge=1, le=12),
    year: int | None = Query(default=None, ge=2000, le=2100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ExpenseBreakdownResponse:
    today = date.today()
    return financial_engine.get_expense_breakdown(
        db, current_user.id, month or today.month, year or today.year
    )


@router.get("/monthly-trends", response_model=MonthlyTrendsResponse)
def get_monthly_trends(
    months: int = Query(default=6, ge=3, le=24),
    month: int | None = Query(default=None, ge=1, le=12),
    year: int | None = Query(default=None, ge=2000, le=2100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MonthlyTrendsResponse:
    return financial_engine.get_monthly_trends(
        db, current_user.id, months_count=months, end_month=month, end_year=year
    )
