import { apiRequest } from "./api.js";
import { requireAuth } from "./auth.js";
import { initAppShell } from "./layout.js";
import {
  confirmAction,
  escapeHtml,
  formatCurrency,
  formatDate,
  setButtonLoading,
  showToast,
  todayIso,
} from "./utils.js";

let currentUser = null;
let goalsCache = [];

function resetGoalForm() {
  document.getElementById("goal-edit-id").value = "";
  document.getElementById("goal-form-title").textContent = "Create Savings Goal";
  document.getElementById("goal-submit-btn").textContent = "Save Goal";
  document.getElementById("goal-cancel-edit").style.display = "none";
  document.getElementById("goal-form").reset();
  document.getElementById("goal-saved").value = "0";
  document.getElementById("goal-form-error").style.display = "none";
}

function startEditGoal(goal) {
  document.getElementById("goal-edit-id").value = goal.id;
  document.getElementById("goal-name").value = goal.goal_name;
  document.getElementById("goal-target").value = Number(goal.target_amount);
  document.getElementById("goal-saved").value = Number(goal.saved_amount);
  document.getElementById("goal-date").value = goal.target_date;
  document.getElementById("goal-desc").value = goal.description || "";
  document.getElementById("goal-form-title").textContent = "Edit Savings Goal";
  document.getElementById("goal-submit-btn").textContent = "Update Goal";
  document.getElementById("goal-cancel-edit").style.display = "inline-flex";
}

function openContributionModal(goal) {
  document.getElementById("contrib-goal-id").value = goal.id;
  document.getElementById("contrib-modal-title").textContent = `Add Deposit: ${goal.goal_name}`;
  document.getElementById("contrib-form").reset();
  document.getElementById("contrib-date").value = todayIso();
  document.getElementById("contrib-error").style.display = "none";
  document.getElementById("contrib-modal").classList.add("open");
}

function closeContributionModal() {
  document.getElementById("contrib-modal").classList.remove("open");
}

async function loadGoals() {
  const listEl = document.getElementById("savings-goals-list");
  listEl.innerHTML = `<div class="loading-state">Loading savings goals...</div>`;

  try {
    goalsCache = await apiRequest("/api/savings");
    const sym = currentUser.currency_symbol || "₹";
    const totalSaved = goalsCache.reduce((acc, g) => acc + Number(g.saved_amount), 0);
    document.getElementById("savings-total-display").textContent = formatCurrency(totalSaved, sym);

    if (goalsCache.length === 0) {
      listEl.innerHTML = `<div class="empty-state">No savings goals yet. Create one for an emergency fund, laptop, education, or travel!</div>`;
      return;
    }

    listEl.innerHTML = goalsCache.map((g) => `
      <article class="card">
        <div style="display:flex; justify-content:space-between; align-items:flex-start; flex-wrap:wrap; gap:0.75rem; margin-bottom:0.65rem;">
          <div>
            <h3 style="margin:0;">${escapeHtml(g.goal_name)}</h3>
            <div style="font-size:0.86rem; color:var(--color-text-muted);">
              Target Date: ${escapeHtml(formatDate(g.target_date))}
              ${g.is_completed ? '<span class="badge badge-ok" style="margin-left:0.5rem;">Goal Reached</span>' : ""}
            </div>
            ${g.description ? `<p style="margin:0.35rem 0 0; font-size:0.9rem; color:var(--color-text-muted);">${escapeHtml(g.description)}</p>` : ""}
          </div>
          <div style="display:flex; gap:0.4rem; flex-wrap:wrap;">
            <button type="button" class="btn btn-accent btn-sm" data-contrib-id="${g.id}">+ Add Deposit</button>
            <button type="button" class="btn btn-secondary btn-sm" data-edit-id="${g.id}">Edit</button>
            <button type="button" class="btn btn-danger btn-sm" data-del-id="${g.id}">Delete</button>
          </div>
        </div>

        <div class="progress-track mb-1">
          <div class="progress-fill savings" style="width:${g.completion_percent}%"></div>
        </div>

        <div class="grid-4" style="font-size:0.88rem; margin-top:0.6rem;">
          <div><span style="color:var(--color-text-muted);">Saved:</span><br><strong>${formatCurrency(g.saved_amount, sym)}</strong> (${g.completion_percent}%)</div>
          <div><span style="color:var(--color-text-muted);">Target:</span><br><strong>${formatCurrency(g.target_amount, sym)}</strong></div>
          <div><span style="color:var(--color-text-muted);">Remaining:</span><br><strong>${formatCurrency(g.remaining_amount, sym)}</strong></div>
          <div><span style="color:var(--color-text-muted);">Required Monthly:</span><br><strong>${formatCurrency(g.required_monthly_savings, sym)}/mo</strong></div>
        </div>
      </article>
    `).join("");

    listEl.querySelectorAll("[data-contrib-id]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const goal = goalsCache.find((g) => g.id === Number(btn.dataset.contribId));
        if (goal) openContributionModal(goal);
      });
    });

    listEl.querySelectorAll("[data-edit-id]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const goal = goalsCache.find((g) => g.id === Number(btn.dataset.editId));
        if (goal) startEditGoal(goal);
      });
    });

    listEl.querySelectorAll("[data-del-id]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const confirmed = await confirmAction(
          "Delete Savings Goal",
          "Delete this savings goal and all its recorded contributions?",
          "Delete Goal"
        );
        if (!confirmed) return;
        try {
          await apiRequest(`/api/savings/${btn.dataset.delId}`, { method: "DELETE" });
          showToast("Savings goal deleted", "success");
          await loadGoals();
        } catch (err) {
          showToast(err.message || "Failed to delete goal", "error");
        }
      });
    });
  } catch (err) {
    listEl.innerHTML = `<div class="alert alert-danger">${escapeHtml(err.message)}</div>`;
  }
}

async function init() {
  currentUser = await requireAuth();
  initAppShell("savings", currentUser);

  document.getElementById("goal-cancel-edit").addEventListener("click", resetGoalForm);
  document.getElementById("contrib-cancel").addEventListener("click", closeContributionModal);

  const goalForm = document.getElementById("goal-form");
  const goalErr = document.getElementById("goal-form-error");
  const goalBtn = document.getElementById("goal-submit-btn");

  goalForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    goalErr.style.display = "none";

    const editId = document.getElementById("goal-edit-id").value;
    const goal_name = document.getElementById("goal-name").value.trim();
    const target_amount = Number(document.getElementById("goal-target").value);
    const saved_amount = Number(document.getElementById("goal-saved").value);
    const target_date = document.getElementById("goal-date").value;
    const description = document.getElementById("goal-desc").value.trim() || null;

    if (!goal_name || !(target_amount > 0) || saved_amount < 0 || !target_date) {
      goalErr.textContent = "Please enter a valid goal name, positive target amount, and target date.";
      goalErr.style.display = "block";
      return;
    }

    setButtonLoading(goalBtn, true, editId ? "Updating..." : "Saving...");
    try {
      const payload = { goal_name, target_amount, saved_amount, target_date, description };
      if (editId) {
        await apiRequest(`/api/savings/${editId}`, { method: "PUT", body: payload });
        showToast("Savings goal updated", "success");
      } else {
        await apiRequest("/api/savings", { method: "POST", body: payload });
        showToast("Savings goal created", "success");
      }
      resetGoalForm();
      await loadGoals();
    } catch (err) {
      goalErr.textContent = err.message || "Could not save goal.";
      goalErr.style.display = "block";
    } finally {
      setButtonLoading(goalBtn, false);
    }
  });

  const contribForm = document.getElementById("contrib-form");
  const contribErr = document.getElementById("contrib-error");
  const contribBtn = document.getElementById("contrib-submit");

  contribForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    contribErr.style.display = "none";

    const goalId = document.getElementById("contrib-goal-id").value;
    const amount = Number(document.getElementById("contrib-amount").value);
    const contribution_date = document.getElementById("contrib-date").value;
    const note = document.getElementById("contrib-note").value.trim() || null;

    if (!(amount > 0) || !contribution_date) {
      contribErr.textContent = "Enter a positive deposit amount and valid date.";
      contribErr.style.display = "block";
      return;
    }

    setButtonLoading(contribBtn, true, "Recording...");
    try {
      await apiRequest(`/api/savings/${goalId}/contributions`, {
        method: "POST",
        body: { amount, contribution_date, note },
      });
      closeContributionModal();
      showToast("Contribution added to goal", "success");
      await loadGoals();
    } catch (err) {
      contribErr.textContent = err.message || "Failed to record contribution.";
      contribErr.style.display = "block";
    } finally {
      setButtonLoading(contribBtn, false);
    }
  });

  await loadGoals();
}

init();
