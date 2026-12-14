"""Savings goals and contribution management service."""

from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.exceptions import NotFoundError
from backend.app.models.savings import SavingsContribution, SavingsGoal
from backend.app.schemas.savings import (
    SavingsContributionCreate,
    SavingsGoalCreate,
    SavingsGoalResponse,
    SavingsGoalUpdate,
)


def _months_until(target_date: date, today: date | None = None) -> int:
    ref = today or date.today()
    if target_date <= ref:
        return 0
    months = (target_date.year - ref.year) * 12 + (target_date.month - ref.month)
    if target_date.day > ref.day:
        months += 1
    return max(1, months)


def enrich_savings_goal(goal: SavingsGoal, today: date | None = None) -> SavingsGoalResponse:
    """Calculate remaining amount, completion %, and required monthly savings."""
    target = Decimal(str(goal.target_amount)).quantize(Decimal("0.01"))
    saved = Decimal(str(goal.saved_amount)).quantize(Decimal("0.01"))
    remaining = max(Decimal("0.00"), (target - saved).quantize(Decimal("0.01")))
    completion = min(100.0, round(float((saved / target) * Decimal("100")), 1)) if target > 0 else 0.0
    is_completed = remaining == Decimal("0.00")

    months_rem = _months_until(goal.target_date, today)
    if is_completed:
        required_monthly = Decimal("0.00")
    elif months_rem <= 1:
        required_monthly = remaining
    else:
        required_monthly = (remaining / Decimal(months_rem)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    return SavingsGoalResponse(
        id=goal.id,
        goal_name=goal.goal_name,
        target_amount=target,
        saved_amount=saved,
        target_date=goal.target_date,
        description=goal.description,
        remaining_amount=remaining,
        completion_percent=completion,
        months_remaining=months_rem,
        required_monthly_savings=required_monthly,
        is_completed=is_completed,
        created_at=goal.created_at,
    )


def list_savings_goals(db: Session, user_id: int) -> list[SavingsGoalResponse]:
    """Return all savings goals belonging to the authenticated user."""
    goals = list(
        db.scalars(
            select(SavingsGoal).where(SavingsGoal.user_id == user_id).order_by(SavingsGoal.target_date.asc())
        ).all()
    )
    return [enrich_savings_goal(goal) for goal in goals]


def get_user_goal(db: Session, user_id: int, goal_id: int) -> SavingsGoal:
    """Fetch a savings goal ensuring ownership."""
    goal = db.scalar(select(SavingsGoal).where(SavingsGoal.id == goal_id, SavingsGoal.user_id == user_id))
    if goal is None:
        raise NotFoundError("Savings goal not found")
    return goal


def create_savings_goal(db: Session, user_id: int, payload: SavingsGoalCreate) -> SavingsGoalResponse:
    """Create a new savings goal."""
    goal = SavingsGoal(
        user_id=user_id,
        goal_name=payload.goal_name,
        target_amount=payload.target_amount,
        saved_amount=payload.saved_amount,
        target_date=payload.target_date,
        description=payload.description,
    )
    db.add(goal)
    db.commit()
    db.refresh(goal)
    return enrich_savings_goal(goal)


def update_savings_goal(db: Session, user_id: int, goal_id: int, payload: SavingsGoalUpdate) -> SavingsGoalResponse:
    """Update an owned savings goal."""
    goal = get_user_goal(db, user_id, goal_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(goal, field, value)
    db.commit()
    db.refresh(goal)
    return enrich_savings_goal(goal)


def delete_savings_goal(db: Session, user_id: int, goal_id: int) -> None:
    """Delete an owned savings goal."""
    goal = get_user_goal(db, user_id, goal_id)
    db.delete(goal)
    db.commit()


def add_contribution(
    db: Session, user_id: int, goal_id: int, payload: SavingsContributionCreate
) -> tuple[SavingsGoalResponse, SavingsContribution]:
    """Record a contribution and update the goal's saved_amount atomically."""
    goal = get_user_goal(db, user_id, goal_id)
    contribution = SavingsContribution(
        user_id=user_id,
        goal_id=goal.id,
        amount=payload.amount,
        contribution_date=payload.contribution_date,
        note=payload.note,
    )
    goal.saved_amount = (Decimal(str(goal.saved_amount)) + Decimal(str(payload.amount))).quantize(Decimal("0.01"))
    db.add(contribution)
    db.commit()
    db.refresh(goal)
    db.refresh(contribution)
    return enrich_savings_goal(goal), contribution


def list_contributions(db: Session, user_id: int, goal_id: int) -> list[SavingsContribution]:
    """List contribution history for an owned savings goal."""
    get_user_goal(db, user_id, goal_id)
    return list(
        db.scalars(
            select(SavingsContribution)
            .where(SavingsContribution.user_id == user_id, SavingsContribution.goal_id == goal_id)
            .order_by(SavingsContribution.contribution_date.desc(), SavingsContribution.id.desc())
        ).all()
    )
