"""Income and expense transaction CRUD and query service."""

from datetime import date
from math import ceil

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from backend.app.core.exceptions import NotFoundError
from backend.app.models.transaction import Transaction
from backend.app.schemas.transaction import TransactionCreate, TransactionUpdate


def list_transactions(
    db: Session,
    user_id: int,
    *,
    tx_type: str | None = None,
    category: str | None = None,
    search: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    month: int | None = None,
    year: int | None = None,
    sort_by: str = "date",
    sort_order: str = "desc",
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[Transaction], int, int]:
    """List user transactions with filtering, search, sorting, and pagination."""
    conditions = [Transaction.user_id == user_id]

    if tx_type in {"income", "expense"}:
        conditions.append(Transaction.type == tx_type)
    if category:
        conditions.append(Transaction.category == category)
    if start_date:
        conditions.append(Transaction.transaction_date >= start_date)
    if end_date:
        conditions.append(Transaction.transaction_date <= end_date)
    if year is not None and month is not None:
        first_day = date(year, month, 1)
        if month == 12:
            next_month = date(year + 1, 1, 1)
        else:
            next_month = date(year, month + 1, 1)
        conditions.append(Transaction.transaction_date >= first_day)
        conditions.append(Transaction.transaction_date < next_month)
    elif year is not None:
        conditions.append(Transaction.transaction_date >= date(year, 1, 1))
        conditions.append(Transaction.transaction_date <= date(year, 12, 31))

    if search:
        pattern = f"%{search.strip()}%"
        conditions.append(
            or_(
                Transaction.description.ilike(pattern),
                Transaction.category.ilike(pattern),
                Transaction.payment_method.ilike(pattern),
            )
        )

    total = db.scalar(select(func.count(Transaction.id)).where(*conditions)) or 0
    total_pages = max(1, ceil(total / page_size)) if total > 0 else 1

    sort_col = Transaction.amount if sort_by == "amount" else Transaction.transaction_date
    order_clause = sort_col.asc() if sort_order == "asc" else sort_col.desc()

    stmt = (
        select(Transaction)
        .where(*conditions)
        .order_by(order_clause, Transaction.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    items = list(db.scalars(stmt).all())
    return items, total, total_pages


def create_transaction(db: Session, user_id: int, payload: TransactionCreate) -> Transaction:
    """Create a transaction scoped strictly to the authenticated user."""
    tx = Transaction(
        user_id=user_id,
        type=payload.type,
        amount=payload.amount,
        category=payload.category,
        description=payload.description,
        payment_method=payload.payment_method,
        transaction_date=payload.transaction_date,
    )
    db.add(tx)
    db.commit()
    db.refresh(tx)
    return tx


def get_user_transaction(db: Session, user_id: int, tx_id: int) -> Transaction:
    """Fetch a transaction ensuring ownership by user_id."""
    tx = db.scalar(select(Transaction).where(Transaction.id == tx_id, Transaction.user_id == user_id))
    if tx is None:
        raise NotFoundError("Transaction not found")
    return tx


def update_transaction(db: Session, user_id: int, tx_id: int, payload: TransactionUpdate) -> Transaction:
    """Update an owned transaction."""
    tx = get_user_transaction(db, user_id, tx_id)
    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(tx, field, value)
    db.commit()
    db.refresh(tx)
    return tx


def delete_transaction(db: Session, user_id: int, tx_id: int) -> None:
    """Delete an owned transaction."""
    tx = get_user_transaction(db, user_id, tx_id)
    db.delete(tx)
    db.commit()
