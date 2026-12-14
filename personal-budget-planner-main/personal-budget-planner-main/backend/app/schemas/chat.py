"""AI Chatbot ("Budget Buddy") schemas."""

from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)

    @field_validator("message")
    @classmethod
    def clean_message(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Message cannot be empty")
        return cleaned


class PurchaseEvaluation(BaseModel):
    detected: bool = False
    purchase_amount: Decimal | None = None
    item_description: str | None = None
    estimated_balance_after_purchase: Decimal | None = None
    monthly_budget_impact: str | None = None
    savings_goal_impact: str | None = None
    risk_level: Literal["low", "moderate", "high"] | None = None
    recommendation_tier: str | None = None


class ChatResponse(BaseModel):
    id: int
    message: str
    response: str
    used_llm: bool
    llm_status: str
    purchase_evaluation: PurchaseEvaluation | None = None
    created_at: datetime


class ChatHistoryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    message: str
    response: str
    created_at: datetime
