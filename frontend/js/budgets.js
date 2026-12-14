import { apiRequest } from "./api.js";
import { requireAuth } from "./auth.js";
import { initAppShell } from "./layout.js";
import {
  confirmAction,
  escapeHtml,
  formatCurrency,
  populateMonthYearSelects,
  setButtonLoading,
  showToast,
} from "./utils.js";

let currentUser = null;

function resetForm() {
  document.getElementById("budget-edit-id").value = "";
  document.getElementById("budget-form-title").textContent = "Set Budget Limit";
  document.getElementById("budget-submit-btn").textContent = "Save Budget";
  document.getElementById("budget-cancel-edit").style.display = "none";
  document.getElementById("budget-category").disabled = false;
  document.getElementById("budget-form").reset();
  document.getElementById("budget-form-error").style.display = "none";
}

function renderBudgetBlock(b, sym) {
  const pct = Math.min(100, b.utilization_percent);
  const fillClass = b.status === "exceeded" ? "exceeded" : b.status === "warning" ? "warning" : "";
  const badgeClass = b.status === "exceeded" ? "badge-danger" : b.status === "warning" ? "badge-warning" : "badge-ok";
  const statusLabel = b.status === "exceeded" ? "Exceeded" : b.status === "warning" ? "Near Limit" : "On Track";
  const remainingLabel = Number(b.remaining) < 0
    ? `Over by ${formatCurrency(Math.abs(Number(b.remaining)), sym)}`
    : `Remaining: ${formatCurrency(b.remaining, sym)}`;

  return `
    <div class="card mb-2" style="background:var(--color-surface-alt);">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.5rem; margin-bottom:0.5rem;">
        <div>
          <strong style="font-size:1.05rem;">${escapeHtml(b.category)}</strong>
          <span class="badge ${badgeClass}" style="margin-left:0.5rem;">${statusLabel} (${b.utilization_percent}%)</span>
        </div>
        <div style="display:flex; gap:0.4rem;">
          <button type="button" class="btn btn-secondary btn-sm" data-edit-budget="${b.id}" data-cat="${escapeHtml(b.category)}" data-limit="${b.monthly_limit}">Edit</button>
          <button type="button" class="btn btn-danger btn-sm" data-del-budget="${b.id}">Delete</button>
        </div>
      </div>
      <div style="display:flex; justify-content:space-between; font-size:0.9rem; margin-bottom:0.35rem; flex-wrap:wrap; gap:0.5rem;">
        <span>Limit: <strong>${formatCurrency(b.monthly_limit, sym)}</strong></span>
        <span>Spent: <strong>${formatCurrency(b.spent, sym)}</strong></span>
        <span>${remainingLabel}</span>
      </div>
      <div class="progress-track">
        <div class="progress-fill ${fillClass}" style="width:${pct}%"></div>
      </div>
    </div>
  `;
}

async function loadBudgets() {
  const month = Number(document.getElementById("budget-month").value);
  const year = Number(document.getElementById("budget-year").value);
  const overallCard = document.getElementById("overall-budget-card");
  const catList = document.getElementById("category-budgets-list");
  const alertsBox = document.getElementById("budget-alerts-container");

  try {
    const data = await apiRequest(`/api/budgets?month=${month}&year=${year}`);
    const sym = currentUser.currency_symbol || "₹";

    if (data.alerts.length > 0) {
      alertsBox.innerHTML = data.alerts
        .map((msg) => `<div class="alert ${msg.includes("exceeded") ? "alert-danger" : "alert-warning"}">${escapeHtml(msg)}</div>`)
        .join("");
    } else {
      alertsBox.innerHTML = "";
    }

    if (data.overall_budget) {
      overallCard.innerHTML = `
        <div class="card-header"><h2 class="card-title">Overall Monthly Budget</h2></div>
        ${renderBudgetBlock(data.overall_budget, sym)}
      `;
    } else {
      overallCard.innerHTML = `
        <div class="card-header"><h2 class="card-title">Overall Monthly Budget</h2></div>
        <p style="margin:0; color:var(--color-text-muted);">
          No overall monthly budget set for this period. Total spent this month: <strong>${formatCurrency(data.total_spent_this_month, sym)}</strong>.
        </p>
      `;
    }

    if (data.category_budgets.length === 0) {
      catList.innerHTML = `<div class="empty-state">No category budgets set for this month yet.</div>`;
    } else {
      catList.innerHTML = data.category_budgets.map((b) => renderBudgetBlock(b, sym)).join("");
    }

    document.querySelectorAll("[data-edit-budget]").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.getElementById("budget-edit-id").value = btn.dataset.editBudget;
        document.getElementById("budget-category").value = btn.dataset.cat;
        document.getElementById("budget-limit").value = Number(btn.dataset.limit);
        document.getElementById("budget-form-title").textContent = "Edit Budget Limit";
        document.getElementById("budget-submit-btn").textContent = "Update Budget";
        document.getElementById("budget-cancel-edit").style.display = "inline-flex";
      });
    });

    document.querySelectorAll("[data-del-budget]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const confirmed = await confirmAction(
          "Delete Budget",
          "Remove this budget limit for the selected month?",
          "Delete"
        );
        if (!confirmed) return;
        try {
          await apiRequest(`/api/budgets/${btn.dataset.delBudget}`, { method: "DELETE" });
          showToast("Budget deleted", "success");
          await loadBudgets();
        } catch (err) {
          showToast(err.message || "Failed to delete budget", "error");
        }
      });
    });
  } catch (err) {
    showToast(err.message || "Failed to load budgets", "error");
  }
}

async function init() {
  currentUser = await requireAuth();
  initAppShell("budgets", currentUser);

  const now = new Date();
  populateMonthYearSelects(
    document.getElementById("budget-month"),
    document.getElementById("budget-year"),
    now.getMonth() + 1,
    now.getFullYear(),
  );

  document.getElementById("budget-month").addEventListener("change", loadBudgets);
  document.getElementById("budget-year").addEventListener("change", loadBudgets);
  document.getElementById("budget-cancel-edit").addEventListener("click", resetForm);

  const form = document.getElementById("budget-form");
  const errBox = document.getElementById("budget-form-error");
  const submitBtn = document.getElementById("budget-submit-btn");

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    errBox.style.display = "none";

    const editId = document.getElementById("budget-edit-id").value;
    const category = document.getElementById("budget-category").value;
    const monthly_limit = Number(document.getElementById("budget-limit").value);
    const month = Number(document.getElementById("budget-month").value);
    const year = Number(document.getElementById("budget-year").value);

    if (!(monthly_limit > 0)) {
      errBox.textContent = "Monthly limit must be greater than zero.";
      errBox.style.display = "block";
      return;
    }

    setButtonLoading(submitBtn, true, editId ? "Updating..." : "Saving...");
    try {
      const payload = { category, monthly_limit, month, year };
      if (editId) {
        await apiRequest(`/api/budgets/${editId}`, { method: "PUT", body: payload });
        showToast("Budget updated", "success");
      } else {
        await apiRequest("/api/budgets", { method: "POST", body: payload });
        showToast("Budget created", "success");
      }
      resetForm();
      await loadBudgets();
    } catch (err) {
      errBox.textContent = err.message || "Could not save budget.";
      errBox.style.display = "block";
    } finally {
      setButtonLoading(submitBtn, false);
    }
  });

  await loadBudgets();
}

init();
