"""Transaction (income and expense) schemas."""

from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

INCOME_CATEGORIES = (
    "Salary",
    "Freelancing",
    "Business",
    "Allowance",
    "Investments",
    "Other income",
)

EXPENSE_CATEGORIES = (
    "Food",
    "Transportation",
    "Shopping",
    "Education",
    "Entertainment",
    "Healthcare",
    "Rent",
    "Bills and utilities",
    "Travel",
    "Other",
)


def _validate_transaction_date(value: date) -> date:
    min_date = date(2000, 1, 1)
    max_date = date.today() + timedelta(days=365)
    if value < min_date or value > max_date:
        raise ValueError(f"Transaction date must be between {min_date.isoformat()} and {max_date.isoformat()}")
    return value


class TransactionCreate(BaseModel):
    type: Literal["income", "expense"]
    amount: Decimal = Field(..., gt=Decimal("0"), le=Decimal("100000000"), decimal_places=2)
    category: str = Field(..., min_length=1, max_length=64)
    description: str = Field(..., min_length=1, max_length=255)
    payment_method: str = Field(..., min_length=1, max_length=64)
    transaction_date: date

    @field_validator("category", "description", "payment_method")
    @classmethod
    def clean_strings(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty")
        return cleaned

    @field_validator("transaction_date")
    @classmethod
    def check_date(cls, value: date) -> date:
        return _validate_transaction_date(value)


class TransactionUpdate(BaseModel):
    type: Literal["income", "expense"] | None = None
    amount: Decimal | None = Field(default=None, gt=Decimal("0"), le=Decimal("100000000"), decimal_places=2)
    category: str | None = Field(default=None, min_length=1, max_length=64)
    description: str | None = Field(default=None, min_length=1, max_length=255)
    payment_method: str | None = Field(default=None, min_length=1, max_length=64)
    transaction_date: date | None = None

    @field_validator("category", "description", "payment_method")
    @classmethod
    def clean_optional_strings(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty")
        return cleaned

    @field_validator("transaction_date")
    @classmethod
    def check_optional_date(cls, value: date | None) -> date | None:
        if value is None:
            return None
        return _validate_transaction_date(value)


class TransactionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    type: Literal["income", "expense"]
    amount: Decimal
    category: str
    description: str
    payment_method: str
    transaction_date: date
    created_at: datetime


class TransactionListResponse(BaseModel):
    items: list[TransactionResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
