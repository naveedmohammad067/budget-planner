import { apiRequest } from "./api.js";
import { requireAuth } from "./auth.js";
import { renderCategoryDoughnut, renderIncomeExpenseBar, renderSpendingTrendLine } from "./charts.js";
import { initAppShell } from "./layout.js";
import { escapeHtml, formatCurrency, populateMonthYearSelects, showToast } from "./utils.js";

let currentUser = null;

async function loadAnalytics() {
  const month = Number(document.getElementById("an-month").value);
  const year = Number(document.getElementById("an-year").value);
  const horizon = Number(document.getElementById("an-horizon").value);

  try {
    const [summary, expenses, trends] = await Promise.all([
      apiRequest(`/api/dashboard/summary?month=${month}&year=${year}`),
      apiRequest(`/api/dashboard/expenses?month=${month}&year=${year}`),
      apiRequest(`/api/dashboard/monthly-trends?months=${horizon}&month=${month}&year=${year}`),
    ]);

    const sym = summary.currency_symbol || currentUser.currency_symbol || "₹";
    const inc = Number(summary.total_income);
    const exp = Number(summary.total_expenses);
    const rate = inc > 0 ? (((inc - exp) / inc) * 100).toFixed(1) : "0.0";
    document.getElementById("an-savings-rate").textContent = `${rate}%`;

    if (expenses.categories.length > 0) {
      const top = expenses.categories[0];
      document.getElementById("an-top-category").textContent = top.category;
      document.getElementById("an-top-category-sub").textContent =
        `${formatCurrency(top.amount, sym)} (${top.percentage}% of expenses)`;
    } else {
      document.getElementById("an-top-category").textContent = "None";
      document.getElementById("an-top-category-sub").textContent = "No expenses this month";
    }

    const totalWindowExp = trends.series.reduce((acc, p) => acc + Number(p.expense), 0);
    const avgExp = trends.series.length > 0 ? totalWindowExp / trends.series.length : 0;
    document.getElementById("an-avg-expense").textContent = formatCurrency(avgExp, sym);
    document.getElementById("an-avg-sub").textContent = `Across ${horizon} months`;

    renderIncomeExpenseBar("an-bar-chart", trends.series, sym);
    renderSpendingTrendLine("an-line-chart", trends.series, sym, true);

    const catWrap = document.getElementById("an-cat-wrap");
    const tableWrap = document.getElementById("an-cat-table");

    if (expenses.categories.length === 0) {
      catWrap.innerHTML = `<div class="empty-state" style="height:100%; display:flex; align-items:center; justify-content:center;">No expense data for this month.</div>`;
      tableWrap.innerHTML = `<div class="empty-state">Add expenses to view category breakdown analytics.</div>`;
    } else {
      if (!document.getElementById("an-cat-chart")) {
        catWrap.innerHTML = `<canvas id="an-cat-chart"></canvas>`;
      }
      renderCategoryDoughnut("an-cat-chart", expenses.categories, sym);

      tableWrap.innerHTML = `
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Category</th>
                <th class="text-right">Spent</th>
                <th class="text-right">Share</th>
              </tr>
            </thead>
            <tbody>
              ${expenses.categories.map((c) => `
                <tr>
                  <td>${escapeHtml(c.category)}</td>
                  <td class="text-right">${formatCurrency(c.amount, sym)}</td>
                  <td class="text-right"><strong>${c.percentage}%</strong></td>
                </tr>
              `).join("")}
            </tbody>
          </table>
        </div>
      `;
    }
  } catch (err) {
    showToast(err.message || "Failed to load analytics", "error");
  }
}

async function init() {
  currentUser = await requireAuth();
  initAppShell("analytics", currentUser);

  const now = new Date();
  populateMonthYearSelects(
    document.getElementById("an-month"),
    document.getElementById("an-year"),
    now.getMonth() + 1,
    now.getFullYear(),
  );

  ["an-month", "an-year", "an-horizon"].forEach((id) => {
    document.getElementById(id).addEventListener("change", loadAnalytics);
  });

  await loadAnalytics();
}

init();
