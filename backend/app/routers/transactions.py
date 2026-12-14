"""Income and expense transaction API endpoints."""

from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.dependencies import get_current_user
from backend.app.models.user import User
from backend.app.schemas.auth import MessageResponse
from backend.app.schemas.transaction import (
    EXPENSE_CATEGORIES,
    INCOME_CATEGORIES,
    TransactionCreate,
    TransactionListResponse,
    TransactionResponse,
    TransactionUpdate,
)
from backend.app.services import transaction_service

router = APIRouter(prefix="/api/transactions", tags=["Transactions"])


@router.get("/categories")
def get_categories(current_user: User = Depends(get_current_user)) -> dict[str, list[str]]:
    return {
        "income": list(INCOME_CATEGORIES),
        "expense": list(EXPENSE_CATEGORIES),
    }


@router.get("", response_model=TransactionListResponse)
def list_transactions(
    type: Literal["income", "expense"] | None = Query(default=None),
    category: str | None = Query(default=None),
    search: str | None = Query(default=None, max_length=120),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    month: int | None = Query(default=None, ge=1, le=12),
    year: int | None = Query(default=None, ge=2000, le=2100),
    sort_by: Literal["date", "amount"] = Query(default="date"),
    sort_order: Literal["asc", "desc"] = Query(default="desc"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TransactionListResponse:
    items, total, total_pages = transaction_service.list_transactions(
        db,
        current_user.id,
        tx_type=type,
        category=category,
        search=search,
        start_date=start_date,
        end_date=end_date,
        month=month,
        year=year,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        page_size=page_size,
    )
    return TransactionListResponse(
        items=[TransactionResponse.model_validate(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.post("", response_model=TransactionResponse, status_code=status.HTTP_201_CREATED)
def create_transaction(
    payload: TransactionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TransactionResponse:
    tx = transaction_service.create_transaction(db, current_user.id, payload)
    return TransactionResponse.model_validate(tx)


@router.put("/{tx_id}", response_model=TransactionResponse)
def update_transaction(
    tx_id: int,
    payload: TransactionUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TransactionResponse:
    tx = transaction_service.update_transaction(db, current_user.id, tx_id, payload)
    return TransactionResponse.model_validate(tx)


@router.delete("/{tx_id}", response_model=MessageResponse)
def delete_transaction(
    tx_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    transaction_service.delete_transaction(db, current_user.id, tx_id)
    return MessageResponse(message="Transaction deleted successfully")
