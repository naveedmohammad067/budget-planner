"""Budget Buddy AI financial assistant API endpoints."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.dependencies import get_current_user
from backend.app.models.user import User
from backend.app.schemas.auth import MessageResponse
from backend.app.schemas.chat import ChatHistoryItem, ChatRequest, ChatResponse
from backend.app.services import llm_service

router = APIRouter(prefix="/api/chat", tags=["Chatbot"])


@router.post("", response_model=ChatResponse)
async def send_chat_message(
    payload: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChatResponse:
    return await llm_service.process_chat_message(db, current_user, payload.message)


@router.get("/history", response_model=list[ChatHistoryItem])
def get_history(
    limit: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ChatHistoryItem]:
    rows = llm_service.get_chat_history(db, current_user.id, limit=limit)
    return [ChatHistoryItem.model_validate(row) for row in rows]


@router.delete("/history", response_model=MessageResponse)
def clear_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    deleted_count = llm_service.clear_chat_history(db, current_user.id)
    return MessageResponse(message=f"Cleared {deleted_count} chat message(s)")
