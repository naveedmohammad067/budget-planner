"""Monthly budget API endpoints."""

from datetime import date

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.dependencies import get_current_user
from backend.app.models.user import User
from backend.app.schemas.auth import MessageResponse
from backend.app.schemas.budget import BudgetCreate, BudgetOverviewResponse, BudgetResponse, BudgetUpdate
from backend.app.services import budget_service

router = APIRouter(prefix="/api/budgets", tags=["Budgets"])


@router.get("", response_model=BudgetOverviewResponse)
def get_budgets(
    month: int | None = Query(default=None, ge=1, le=12),
    year: int | None = Query(default=None, ge=2000, le=2100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BudgetOverviewResponse:
    today = date.today()
    return budget_service.get_budget_overview(
        db, current_user.id, month or today.month, year or today.year
    )


@router.post("", response_model=BudgetResponse, status_code=status.HTTP_201_CREATED)
def create_budget(
    payload: BudgetCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BudgetResponse:
    return budget_service.create_budget(db, current_user.id, payload)


@router.put("/{budget_id}", response_model=BudgetResponse)
def update_budget(
    budget_id: int,
    payload: BudgetUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BudgetResponse:
    return budget_service.update_budget(db, current_user.id, budget_id, payload)


@router.delete("/{budget_id}", response_model=MessageResponse)
def delete_budget(
    budget_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    budget_service.delete_budget(db, current_user.id, budget_id)
    return MessageResponse(message="Budget deleted successfully")
