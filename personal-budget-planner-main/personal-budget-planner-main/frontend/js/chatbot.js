import { apiRequest } from "./api.js";
import { requireAuth } from "./auth.js";
import { initAppShell } from "./layout.js";
import { confirmAction, escapeHtml, formatCurrency, setButtonLoading, showToast } from "./utils.js";

let currentUser = null;

function appendMessageBubble(role, text) {
  const container = document.getElementById("chat-messages");
  const empty = container.querySelector(".empty-state");
  if (empty) empty.remove();

  const bubble = document.createElement("div");
  bubble.className = `chat-bubble ${role}`;
  bubble.textContent = text;
  container.appendChild(bubble);
  container.scrollTop = container.scrollHeight;
  return bubble;
}

function renderPurchaseEvaluation(evalData) {
  const panel = document.getElementById("purchase-eval-panel");
  const body = document.getElementById("purchase-eval-body");
  if (!evalData || !evalData.detected) {
    panel.style.display = "none";
    return;
  }
  const sym = currentUser.currency_symbol || "₹";
  const badgeCls = evalData.risk_level === "high"
    ? "badge-danger"
    : evalData.risk_level === "moderate"
      ? "badge-warning"
      : "badge-ok";

  body.innerHTML = `
    <div class="mb-1"><span class="badge ${badgeCls}">${escapeHtml(evalData.recommendation_tier || "")}</span></div>
    <p style="margin-bottom:0.4rem;"><strong>Purchase Amount:</strong> ${formatCurrency(evalData.purchase_amount, sym)}</p>
    <p style="margin-bottom:0.4rem;"><strong>Est. Balance After:</strong> ${formatCurrency(evalData.estimated_balance_after_purchase, sym)}</p>
    <p style="margin-bottom:0.4rem;"><strong>Budget Impact:</strong> ${escapeHtml(evalData.monthly_budget_impact || "")}</p>
    <p style="margin-bottom:0;"><strong>Savings Impact:</strong> ${escapeHtml(evalData.savings_goal_impact || "")}</p>
  `;
  panel.style.display = "block";
}

async function loadChatHistory() {
  const container = document.getElementById("chat-messages");
  container.innerHTML = `<div class="loading-state">Loading conversation history...</div>`;
  try {
    const history = await apiRequest("/api/chat/history");
    container.innerHTML = "";
    if (history.length === 0) {
      container.innerHTML = `
        <div class="empty-state">
          Hi ${escapeHtml(currentUser.name)}! I'm <strong>Budget Buddy</strong>. Ask me about your spending, remaining budgets, savings goals, or whether a planned purchase fits your budget.
        </div>
      `;
      return;
    }
    history.forEach((turn) => {
      appendMessageBubble("user", turn.message);
      appendMessageBubble("assistant", turn.response);
    });
  } catch (err) {
    container.innerHTML = `<div class="alert alert-danger">${escapeHtml(err.message)}</div>`;
  }
}

async function sendMessage(text) {
  const errBox = document.getElementById("chat-error");
  const sendBtn = document.getElementById("chat-send-btn");
  const input = document.getElementById("chat-input");
  errBox.style.display = "none";

  const trimmed = text.trim();
  if (!trimmed) return;

  appendMessageBubble("user", trimmed);
  const loadingBubble = appendMessageBubble("assistant", "Budget Buddy is checking your balances, budgets, and goals...");
  input.value = "";
  setButtonLoading(sendBtn, true, "Thinking...");

  try {
    const res = await apiRequest("/api/chat", {
      method: "POST",
      body: { message: trimmed },
    });
    loadingBubble.textContent = res.response;
    renderPurchaseEvaluation(res.purchase_evaluation);
  } catch (err) {
    loadingBubble.remove();
    errBox.textContent = err.message || "Unable to reach Budget Buddy right now.";
    errBox.style.display = "block";
  } finally {
    setButtonLoading(sendBtn, false);
    const container = document.getElementById("chat-messages");
    container.scrollTop = container.scrollHeight;
  }
}

async function init() {
  currentUser = await requireAuth();
  initAppShell("chatbot", currentUser);

  await loadChatHistory();

  const form = document.getElementById("chat-form");
  const input = document.getElementById("chat-input");

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    sendMessage(input.value);
  });

  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage(input.value);
    }
  });

  document.querySelectorAll(".chip-btn[data-prompt]").forEach((btn) => {
    btn.addEventListener("click", () => sendMessage(btn.dataset.prompt));
  });

  document.getElementById("chat-clear-btn").addEventListener("click", async () => {
    const confirmed = await confirmAction(
      "Clear Chat History",
      "Clear all previous Budget Buddy messages from your conversation history?",
      "Clear History"
    );
    if (!confirmed) return;
    try {
      await apiRequest("/api/chat/history", { method: "DELETE" });
      document.getElementById("purchase-eval-panel").style.display = "none";
      showToast("Conversation cleared", "success");
      await loadChatHistory();
    } catch (err) {
      showToast(err.message || "Failed to clear chat history", "error");
    }
  });
}

init();
