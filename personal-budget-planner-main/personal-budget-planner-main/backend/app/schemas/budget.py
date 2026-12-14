"""Monthly budget schemas."""

from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class BudgetCreate(BaseModel):
    category: str = Field(..., min_length=1, max_length=64)
    monthly_limit: Decimal = Field(..., gt=Decimal("0"), le=Decimal("100000000"), decimal_places=2)
    month: int = Field(..., ge=1, le=12)
    year: int = Field(..., ge=2000, le=2100)

    @field_validator("category")
    @classmethod
    def clean_category(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Category cannot be blank")
        return "Overall" if cleaned.lower() == "overall" else cleaned


class BudgetUpdate(BaseModel):
    category: str | None = Field(default=None, min_length=1, max_length=64)
    monthly_limit: Decimal | None = Field(default=None, gt=Decimal("0"), le=Decimal("100000000"), decimal_places=2)
    month: int | None = Field(default=None, ge=1, le=12)
    year: int | None = Field(default=None, ge=2000, le=2100)

    @field_validator("category")
    @classmethod
    def clean_category(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Category cannot be blank")
        return "Overall" if cleaned.lower() == "overall" else cleaned


class BudgetResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    category: str
    monthly_limit: Decimal
    month: int
    year: int
    spent: Decimal = Decimal("0.00")
    remaining: Decimal = Decimal("0.00")
    utilization_percent: float = 0.0
    status: Literal["ok", "warning", "exceeded"] = "ok"
    alert_message: str | None = None


class BudgetOverviewResponse(BaseModel):
    month: int
    year: int
    overall_budget: BudgetResponse | None
    category_budgets: list[BudgetResponse]
    total_allocated_categories: Decimal
    total_spent_this_month: Decimal
    alerts: list[str]
