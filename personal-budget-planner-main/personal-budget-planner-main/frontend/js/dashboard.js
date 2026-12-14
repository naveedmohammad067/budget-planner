import { apiRequest } from "./api.js";
import { requireAuth } from "./auth.js";
import { renderCategoryDoughnut, renderIncomeExpenseBar, renderSpendingTrendLine } from "./charts.js";
import { initAppShell } from "./layout.js";
import { escapeHtml, formatCurrency, formatDate, populateMonthYearSelects, showToast } from "./utils.js";

let currentUser = null;

async function loadDashboard() {
  const month = Number(document.getElementById("dash-month").value);
  const year = Number(document.getElementById("dash-year").value);

  try {
    const [summary, expensesData, trendsData] = await Promise.all([
      apiRequest(`/api/dashboard/summary?month=${month}&year=${year}`),
      apiRequest(`/api/dashboard/expenses?month=${month}&year=${year}`),
      apiRequest(`/api/dashboard/monthly-trends?months=6&month=${month}&year=${year}`),
    ]);

    const sym = summary.currency_symbol || currentUser.currency_symbol || "₹";

    document.getElementById("kpi-income").textContent = formatCurrency(summary.total_income, sym);
    document.getElementById("kpi-expenses").textContent = formatCurrency(summary.total_expenses, sym);
    document.getElementById("kpi-balance").textContent = formatCurrency(summary.available_balance, sym);
    document.getElementById("kpi-cumulative-sub").textContent = `All-time net: ${formatCurrency(summary.cumulative_balance, sym)}`;
    document.getElementById("kpi-savings").textContent = formatCurrency(summary.total_savings, sym);
    document.getElementById("kpi-savings-sub").textContent = summary.total_savings_target > 0
      ? `${summary.savings_progress_percent}% of ${formatCurrency(summary.total_savings_target, sym)} target`
      : "No savings goals yet";

    if (summary.budget_utilization_percent !== null) {
      document.getElementById("kpi-budget-util").textContent = `${summary.budget_utilization_percent}%`;
      document.getElementById("kpi-budget-sub").textContent =
        `Remaining: ${formatCurrency(summary.budget_remaining, sym)} of ${formatCurrency(summary.overall_budget_limit, sym)}`;
    } else {
      document.getElementById("kpi-budget-util").textContent = "Not Set";
      document.getElementById("kpi-budget-sub").textContent = "Create a budget in Budget Planner";
    }

    // Charts
    const catWrap = document.getElementById("cat-chart-wrap");
    if (expensesData.categories.length === 0) {
      catWrap.innerHTML = `<div class="empty-state" style="height:100%; display:flex; align-items:center; justify-content:center;">No expenses recorded for this month yet.</div>`;
    } else {
      if (!document.getElementById("dash-category-chart")) {
        catWrap.innerHTML = `<canvas id="dash-category-chart"></canvas>`;
      }
      renderCategoryDoughnut("dash-category-chart", expensesData.categories, sym);
    }

    renderIncomeExpenseBar("dash-bar-chart", trendsData.series, sym);
    renderSpendingTrendLine("dash-line-chart", trendsData.series, sym, false);

    // Budgets summary
    const budgetsBox = document.getElementById("dash-budgets-list");
    if (summary.budgets.length === 0) {
      budgetsBox.innerHTML = `<div class="empty-state">No budgets configured for this month. <a href="/budgets">Set a monthly budget</a>.</div>`;
    } else {
      budgetsBox.innerHTML = summary.budgets.slice(0, 5).map((b) => {
        const pct = Math.min(100, b.utilization_percent);
        const fillClass = b.status === "exceeded" ? "exceeded" : b.status === "warning" ? "warning" : "";
        return `
          <div class="mb-2">
            <div style="display:flex; justify-content:space-between; font-size:0.9rem; margin-bottom:0.25rem;">
              <strong>${escapeHtml(b.category)}</strong>
              <span>${formatCurrency(b.spent, sym)} / ${formatCurrency(b.monthly_limit, sym)} (${b.utilization_percent}%)</span>
            </div>
            <div class="progress-track"><div class="progress-fill ${fillClass}" style="width:${pct}%"></div></div>
          </div>
        `;
      }).join("");
    }

    // Savings summary
    const savingsBox = document.getElementById("dash-savings-list");
    if (summary.savings_goals.length === 0) {
      savingsBox.innerHTML = `<div class="empty-state">No savings goals yet. <a href="/savings">Create your first goal</a>.</div>`;
    } else {
      savingsBox.innerHTML = summary.savings_goals.slice(0, 4).map((g) => `
        <div class="mb-2">
          <div style="display:flex; justify-content:space-between; font-size:0.9rem; margin-bottom:0.25rem;">
            <strong>${escapeHtml(g.goal_name)}</strong>
            <span>${formatCurrency(g.saved_amount, sym)} / ${formatCurrency(g.target_amount, sym)} (${g.completion_percent}%)</span>
          </div>
          <div class="progress-track"><div class="progress-fill savings" style="width:${g.completion_percent}%"></div></div>
        </div>
      `).join("");
    }

    // Recent transactions
    const recentBox = document.getElementById("dash-recent-tx");
    if (summary.recent_transactions.length === 0) {
      recentBox.innerHTML = `<div class="empty-state">No transactions recorded in this month. Add <a href="/income">income</a> or <a href="/expenses">expenses</a> to see activity here.</div>`;
    } else {
      recentBox.innerHTML = `
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Date</th>
                <th>Type</th>
                <th>Category</th>
                <th>Description</th>
                <th>Method</th>
                <th class="text-right">Amount</th>
              </tr>
            </thead>
            <tbody>
              ${summary.recent_transactions.map((tx) => `
                <tr>
                  <td>${escapeHtml(formatDate(tx.transaction_date))}</td>
                  <td><span class="badge ${tx.type === "income" ? "badge-income" : "badge-expense"}">${escapeHtml(tx.type)}</span></td>
                  <td>${escapeHtml(tx.category)}</td>
                  <td>${escapeHtml(tx.description)}</td>
                  <td>${escapeHtml(tx.payment_method)}</td>
                  <td class="text-right" style="font-weight:700;">${tx.type === "income" ? "+" : "-"}${formatCurrency(tx.amount, sym)}</td>
                </tr>
              `).join("")}
            </tbody>
          </table>
        </div>
      `;
    }
  } catch (err) {
    showToast(err.message || "Failed to load dashboard data", "error");
  }
}

async function init() {
  currentUser = await requireAuth();
  initAppShell("dashboard", currentUser);

  const now = new Date();
  populateMonthYearSelects(
    document.getElementById("dash-month"),
    document.getElementById("dash-year"),
    now.getMonth() + 1,
    now.getFullYear(),
  );

  document.getElementById("dash-apply").addEventListener("click", loadDashboard);
  document.getElementById("dash-month").addEventListener("change", loadDashboard);
  document.getElementById("dash-year").addEventListener("change", loadDashboard);

  await loadDashboard();
}

init();
