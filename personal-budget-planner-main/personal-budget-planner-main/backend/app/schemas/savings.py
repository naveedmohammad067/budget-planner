"""Savings goal and contribution schemas."""

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class SavingsGoalCreate(BaseModel):
    goal_name: str = Field(..., min_length=1, max_length=120)
    target_amount: Decimal = Field(..., gt=Decimal("0"), le=Decimal("100000000"), decimal_places=2)
    saved_amount: Decimal = Field(default=Decimal("0.00"), ge=Decimal("0"), le=Decimal("100000000"), decimal_places=2)
    target_date: date
    description: str | None = Field(default=None, max_length=1000)

    @field_validator("goal_name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Goal name cannot be blank")
        return cleaned

    @field_validator("target_date")
    @classmethod
    def check_target_date(cls, value: date) -> date:
        if value < date(2000, 1, 1) or value > date(2100, 12, 31):
            raise ValueError("Target date must be between 2000-01-01 and 2100-12-31")
        return value


class SavingsGoalUpdate(BaseModel):
    goal_name: str | None = Field(default=None, min_length=1, max_length=120)
    target_amount: Decimal | None = Field(default=None, gt=Decimal("0"), le=Decimal("100000000"), decimal_places=2)
    saved_amount: Decimal | None = Field(default=None, ge=Decimal("0"), le=Decimal("100000000"), decimal_places=2)
    target_date: date | None = None
    description: str | None = Field(default=None, max_length=1000)

    @field_validator("goal_name")
    @classmethod
    def clean_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Goal name cannot be blank")
        return cleaned


class SavingsContributionCreate(BaseModel):
    amount: Decimal = Field(..., gt=Decimal("0"), le=Decimal("100000000"), decimal_places=2)
    contribution_date: date = Field(default_factory=date.today)
    note: str | None = Field(default=None, max_length=255)


class SavingsContributionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    goal_id: int
    amount: Decimal
    contribution_date: date
    note: str | None
    created_at: datetime


class SavingsGoalResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    goal_name: str
    target_amount: Decimal
    saved_amount: Decimal
    target_date: date
    description: str | None
    remaining_amount: Decimal
    completion_percent: float
    months_remaining: int
    required_monthly_savings: Decimal
    is_completed: bool
    created_at: datetime
