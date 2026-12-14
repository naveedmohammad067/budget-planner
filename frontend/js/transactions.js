import { apiRequest } from "./api.js";
import { requireAuth } from "./auth.js";
import { initAppShell } from "./layout.js";
import { confirmAction, escapeHtml, formatCurrency, formatDate, showToast } from "./utils.js";

let currentUser = null;
let currentPage = 1;
const PAGE_SIZE = 15;

async function populateCategories() {
  const select = document.getElementById("tx-category");
  try {
    const cats = await apiRequest("/api/transactions/categories");
    const all = [...cats.income, ...cats.expense];
    select.innerHTML = `<option value="">All Categories</option>` +
      all.map((c) => `<option value="${escapeHtml(c)}">${escapeHtml(c)}</option>`).join("");
  } catch {
    // Keep default option if lookup fails
  }
}

async function loadHistory() {
  const container = document.getElementById("tx-table-container");
  const pagBar = document.getElementById("tx-pagination");
  container.innerHTML = `<div class="loading-state">Loading transactions...</div>`;

  const [sortBy, sortOrder] = document.getElementById("tx-sort").value.split(":");
  const params = new URLSearchParams({
    page: String(currentPage),
    page_size: String(PAGE_SIZE),
    sort_by: sortBy,
    sort_order: sortOrder,
  });

  const search = document.getElementById("tx-search").value.trim();
  const type = document.getElementById("tx-type").value;
  const cat = document.getElementById("tx-category").value;
  const start = document.getElementById("tx-start").value;
  const end = document.getElementById("tx-end").value;

  if (search) params.set("search", search);
  if (type) params.set("type", type);
  if (cat) params.set("category", cat);
  if (start) params.set("start_date", start);
  if (end) params.set("end_date", end);

  try {
    const res = await apiRequest(`/api/transactions?${params.toString()}`);
    const sym = currentUser.currency_symbol || "₹";

    if (res.items.length === 0) {
      container.innerHTML = `<div class="empty-state">No transactions found matching your filters.</div>`;
      pagBar.innerHTML = "";
      return;
    }

    container.innerHTML = `
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Date</th>
              <th>Type</th>
              <th>Category</th>
              <th>Description</th>
              <th>Payment Method</th>
              <th class="text-right">Amount</th>
              <th class="text-right">Action</th>
            </tr>
          </thead>
          <tbody>
            ${res.items.map((tx) => `
              <tr>
                <td>${escapeHtml(formatDate(tx.transaction_date))}</td>
                <td><span class="badge ${tx.type === "income" ? "badge-income" : "badge-expense"}">${escapeHtml(tx.type)}</span></td>
                <td>${escapeHtml(tx.category)}</td>
                <td>${escapeHtml(tx.description)}</td>
                <td>${escapeHtml(tx.payment_method)}</td>
                <td class="text-right" style="font-weight:700; color:${tx.type === "income" ? "var(--color-accent-dark)" : "var(--color-primary-dark)"};">
                  ${tx.type === "income" ? "+" : "-"}${formatCurrency(tx.amount, sym)}
                </td>
                <td class="text-right">
                  <button type="button" class="btn btn-danger btn-sm" data-del-tx="${tx.id}">Delete</button>
                </td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      </div>
    `;

    container.querySelectorAll("[data-del-tx]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const confirmed = await confirmAction(
          "Delete Transaction",
          "Delete this transaction permanently? Budgets and dashboard totals will recalculate immediately.",
          "Delete"
        );
        if (!confirmed) return;
        try {
          await apiRequest(`/api/transactions/${btn.dataset.delTx}`, { method: "DELETE" });
          showToast("Transaction deleted", "success");
          await loadHistory();
        } catch (err) {
          showToast(err.message || "Failed to delete transaction", "error");
        }
      });
    });

    pagBar.innerHTML = `
      <span style="font-size:0.9rem; color:var(--color-text-muted);">
        Showing page ${res.page} of ${res.total_pages} (${res.total} total record${res.total === 1 ? "" : "s"})
      </span>
      <div style="display:flex; gap:0.5rem;">
        <button type="button" class="btn btn-outline btn-sm" id="tx-prev" ${res.page <= 1 ? "disabled" : ""}>Previous</button>
        <button type="button" class="btn btn-outline btn-sm" id="tx-next" ${res.page >= res.total_pages ? "disabled" : ""}>Next</button>
      </div>
    `;

    document.getElementById("tx-prev").addEventListener("click", () => {
      if (currentPage > 1) {
        currentPage -= 1;
        loadHistory();
      }
    });
    document.getElementById("tx-next").addEventListener("click", () => {
      if (currentPage < res.total_pages) {
        currentPage += 1;
        loadHistory();
      }
    });
  } catch (err) {
    container.innerHTML = `<div class="alert alert-danger">${escapeHtml(err.message)}</div>`;
  }
}

async function init() {
  currentUser = await requireAuth();
  initAppShell("transactions", currentUser);
  await populateCategories();

  ["tx-search", "tx-type", "tx-category", "tx-start", "tx-end", "tx-sort"].forEach((id) => {
    const el = document.getElementById(id);
    el.addEventListener(id === "tx-search" ? "input" : "change", () => {
      currentPage = 1;
      loadHistory();
    });
  });

  document.getElementById("tx-reset-filters").addEventListener("click", () => {
    document.getElementById("tx-search").value = "";
    document.getElementById("tx-type").value = "";
    document.getElementById("tx-category").value = "";
    document.getElementById("tx-start").value = "";
    document.getElementById("tx-end").value = "";
    document.getElementById("tx-sort").value = "date:desc";
    currentPage = 1;
    loadHistory();
  });

  await loadHistory();
}

init();
