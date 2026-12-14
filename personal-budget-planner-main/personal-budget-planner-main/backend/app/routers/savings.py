"""Savings goals and contribution API endpoints."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.dependencies import get_current_user
from backend.app.models.user import User
from backend.app.schemas.auth import MessageResponse
from backend.app.schemas.savings import (
    SavingsContributionCreate,
    SavingsContributionResponse,
    SavingsGoalCreate,
    SavingsGoalResponse,
    SavingsGoalUpdate,
)
from backend.app.services import savings_service

router = APIRouter(prefix="/api/savings", tags=["Savings"])


@router.get("", response_model=list[SavingsGoalResponse])
def list_goals(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[SavingsGoalResponse]:
    return savings_service.list_savings_goals(db, current_user.id)


@router.post("", response_model=SavingsGoalResponse, status_code=status.HTTP_201_CREATED)
def create_goal(
    payload: SavingsGoalCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SavingsGoalResponse:
    return savings_service.create_savings_goal(db, current_user.id, payload)


@router.put("/{goal_id}", response_model=SavingsGoalResponse)
def update_goal(
    goal_id: int,
    payload: SavingsGoalUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SavingsGoalResponse:
    return savings_service.update_savings_goal(db, current_user.id, goal_id, payload)


@router.delete("/{goal_id}", response_model=MessageResponse)
def delete_goal(
    goal_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    savings_service.delete_savings_goal(db, current_user.id, goal_id)
    return MessageResponse(message="Savings goal deleted successfully")


@router.post("/{goal_id}/contributions", response_model=SavingsGoalResponse, status_code=status.HTTP_201_CREATED)
def add_contribution(
    goal_id: int,
    payload: SavingsContributionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SavingsGoalResponse:
    goal_resp, _contrib = savings_service.add_contribution(db, current_user.id, goal_id, payload)
    return goal_resp


@router.get("/{goal_id}/contributions", response_model=list[SavingsContributionResponse])
def list_contributions(
    goal_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[SavingsContributionResponse]:
    rows = savings_service.list_contributions(db, current_user.id, goal_id)
    return [SavingsContributionResponse.model_validate(r) for r in rows]
