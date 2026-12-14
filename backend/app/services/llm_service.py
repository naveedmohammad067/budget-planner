"""Hybrid AI Chatbot ("Budget Buddy") service.

Combines deterministic financial calculations from `financial_engine.py` with
an external LLM API call using server-side environment credentials.
"""

import json

import httpx
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from backend.app.config import get_settings
from backend.app.models.chat import ChatHistory
from backend.app.models.user import User
from backend.app.schemas.chat import ChatResponse, PurchaseEvaluation
from backend.app.services.financial_engine import (
    build_financial_context_snapshot,
    evaluate_purchase_question,
)


def _build_system_prompt(context: dict, purchase_eval: PurchaseEvaluation) -> str:
    purchase_block = (
        json.dumps(purchase_eval.model_dump(mode="json"), indent=2)
        if purchase_eval.detected
        else "No specific purchase affordability query detected."
    )
    return f"""You are "Budget Buddy", a helpful, accurate, and privacy-conscious personal financial assistant inside the Personal Budget and Savings Planner application.

STRICT GROUNDING RULES:
1. Rely ONLY on the verified financial JSON data and purchase evaluation provided below.
2. NEVER invent transactions, balances, budgets, savings goals, or mathematical calculations.
3. NEVER claim access to bank accounts, credit cards, or external financial institutions that the user has not recorded here.
4. If the user states a balance or number in their message that differs from their recorded database balance, politely note the verified database numbers while answering clearly.
5. Keep your advice practical, concise, empathetic, and structured with bullet points when analyzing a purchase or spending pattern.
6. When a purchase evaluation is present, include:
   - Purchase amount
   - Estimated balance after purchase
   - Impact on monthly budget
   - Impact on savings goals
   - Potential financial risks
   - The recommendation tier and cheaper alternatives when helpful.

VERIFIED USER FINANCIAL CONTEXT:
{json.dumps(context, indent=2)}

VERIFIED PURCHASE ENGINE EVALUATION:
{purchase_block}
"""


def _format_engine_only_response(
    user_message: str,
    context: dict,
    purchase_eval: PurchaseEvaluation,
    llm_notice: str,
) -> str:
    """Transparent deterministic response when LLM API key is unset or unavailable.

    Explicitly discloses LLM unavailability instead of mimicking an AI conversation.
    """
    c = context["currency"]
    lines = [f"[Financial Calculation Engine — {llm_notice}]", ""]

    if purchase_eval.detected:
        item_label = purchase_eval.item_description or "this purchase"
        lines.extend(
            [
                f"Purchase Evaluation for {item_label}:",
                f"- Purchase Amount: {c}{purchase_eval.purchase_amount}",
                f"- Recorded Monthly Available Balance: {c}{context['monthly_available_balance']} (Cumulative Balance: {c}{context['cumulative_balance']})",
                f"- Estimated Balance After Purchase: {c}{purchase_eval.estimated_balance_after_purchase}",
                f"- Monthly Budget Impact: {purchase_eval.monthly_budget_impact}",
                f"- Savings Goal Impact: {purchase_eval.savings_goal_impact}",
                f"- Risk Level: {purchase_eval.risk_level.capitalize() if purchase_eval.risk_level else 'N/A'}",
                f"- Recommendation: {purchase_eval.recommendation_tier}",
            ]
        )
        return "\n".join(lines)

    lines.extend(
        [
            f"Verified Summary for {context['current_month']} (as of {context['as_of_date']}):",
            f"- Monthly Income: {c}{context['monthly_income']}",
            f"- Monthly Expenses: {c}{context['monthly_expenses']}",
            f"- Monthly Available Balance: {c}{context['monthly_available_balance']}",
            f"- Cumulative Net Balance: {c}{context['cumulative_balance']}",
            f"- Total Savings Across Goals: {c}{context['total_savings']} / {c}{context['total_savings_target']}",
            f"- Monthly Savings Commitment: {c}{context['monthly_savings_commitment']}",
        ]
    )
    if context["budget_alerts"]:
        lines.append("- Budget Alerts: " + "; ".join(context["budget_alerts"]))
    if context["expense_breakdown"]:
        top = context["expense_breakdown"][0]
        lines.append(f"- Top Expense Category: {top['category']} ({c}{top['amount']}, {top['percentage']}%)")
    lines.append("")
    lines.append("Configure LLM_API_KEY in `.env` to enable natural-language conversational coaching from Budget Buddy.")
    return "\n".join(lines)


async def _call_gemini_api(system_prompt: str, history_turns: list[ChatHistory], user_message: str) -> str:
    settings = get_settings()
    model = settings.llm_model or "gemini-2.5-flash"
    base = settings.llm_base_url.rstrip("/") if settings.llm_base_url else "https://generativelanguage.googleapis.com"
    url = f"{base}/v1beta/models/{model}:generateContent"

    contents = []
    for turn in history_turns[-6:]:
        contents.append({"role": "user", "parts": [{"text": turn.message}]})
        contents.append({"role": "model", "parts": [{"text": turn.response}]})
    contents.append({"role": "user", "parts": [{"text": user_message}]})

    payload = {
        "system_instruction": {"parts": [{"text": system_prompt}]},
        "contents": contents,
        "generationConfig": {"temperature": 0.3, "maxOutputTokens": 900},
    }
    headers = {"x-goog-api-key": settings.llm_api_key, "Content-Type": "application/json"}

    async with httpx.AsyncClient(timeout=settings.llm_timeout_seconds) as client:
        resp = await client.post(url, json=payload, headers=headers)
        resp.raise_for_status()
        data = resp.json()

    candidates = data.get("candidates") or []
    if not candidates:
        raise ValueError("Gemini API returned no candidates")
    parts = candidates[0].get("content", {}).get("parts", [])
    text = "".join(part.get("text", "") for part in parts).strip()
    if not text:
        raise ValueError("Gemini API returned empty response text")
    return text


async def _call_openai_compatible_api(
    system_prompt: str, history_turns: list[ChatHistory], user_message: str
) -> str:
    settings = get_settings()
    model = settings.llm_model or "gpt-4o-mini"
    base = settings.llm_base_url.rstrip("/") if settings.llm_base_url else "https://api.openai.com"
    url = f"{base}/v1/chat/completions"

    messages = [{"role": "system", "content": system_prompt}]
    for turn in history_turns[-6:]:
        messages.append({"role": "user", "content": turn.message})
        messages.append({"role": "assistant", "content": turn.response})
    messages.append({"role": "user", "content": user_message})

    payload = {"model": model, "messages": messages, "temperature": 0.3, "max_tokens": 900}
    headers = {"Authorization": f"Bearer {settings.llm_api_key}", "Content-Type": "application/json"}

    async with httpx.AsyncClient(timeout=settings.llm_timeout_seconds) as client:
        resp = await client.post(url, json=payload, headers=headers)
        resp.raise_for_status()
        data = resp.json()

    choices = data.get("choices") or []
    if not choices:
        raise ValueError("LLM API returned no choices")
    text = (choices[0].get("message", {}).get("content") or "").strip()
    if not text:
        raise ValueError("LLM API returned empty message content")
    return text


async def process_chat_message(db: Session, user: User, user_message: str) -> ChatResponse:
    """Calculate verified user context, invoke LLM if configured, and persist chat history."""
    settings = get_settings()
    context = build_financial_context_snapshot(db, user)
    purchase_eval = evaluate_purchase_question(user_message, context)

    recent_history = list(
        db.scalars(
            select(ChatHistory)
            .where(ChatHistory.user_id == user.id)
            .order_by(ChatHistory.created_at.desc(), ChatHistory.id.desc())
            .limit(6)
        ).all()
    )
    recent_history.reverse()

    used_llm = False
    llm_status = "unconfigured"
    reply_text = ""

    if settings.llm_api_key.strip():
        system_prompt = _build_system_prompt(context, purchase_eval)
        provider = settings.llm_provider.strip().lower()
        try:
            if provider == "gemini":
                reply_text = await _call_gemini_api(system_prompt, recent_history, user_message)
            elif provider in {"openai", "openai_compatible"}:
                reply_text = await _call_openai_compatible_api(system_prompt, recent_history, user_message)
            else:
                raise ValueError(f"Unsupported LLM_PROVIDER '{settings.llm_provider}'")
            used_llm = True
            llm_status = f"connected:{provider}"
        except Exception as exc:
            llm_status = f"error:{type(exc).__name__}"
            reply_text = _format_engine_only_response(
                user_message,
                context,
                purchase_eval,
                f"External LLM API request failed ({type(exc).__name__}); showing verified calculations only",
            )
    else:
        reply_text = _format_engine_only_response(
            user_message,
            context,
            purchase_eval,
            "LLM_API_KEY is not configured; showing verified calculations only",
        )

    entry = ChatHistory(user_id=user.id, message=user_message, response=reply_text)
    db.add(entry)
    db.commit()
    db.refresh(entry)

    return ChatResponse(
        id=entry.id,
        message=entry.message,
        response=entry.response,
        used_llm=used_llm,
        llm_status=llm_status,
        purchase_evaluation=purchase_eval if purchase_eval.detected else None,
        created_at=entry.created_at,
    )


def get_chat_history(db: Session, user_id: int, limit: int = 50) -> list[ChatHistory]:
    """Return user's chat history ordered oldest-to-newest for display."""
    rows = list(
        db.scalars(
            select(ChatHistory)
            .where(ChatHistory.user_id == user_id)
            .order_by(ChatHistory.created_at.desc(), ChatHistory.id.desc())
            .limit(limit)
        ).all()
    )
    rows.reverse()
    return rows


def clear_chat_history(db: Session, user_id: int) -> int:
    """Delete all chat history entries owned by the authenticated user."""
    result = db.execute(delete(ChatHistory).where(ChatHistory.user_id == user_id))
    db.commit()
    return int(result.rowcount or 0)
