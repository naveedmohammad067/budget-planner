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
let loadedItems = [];

function resetForm() {
  document.getElementById("expense-edit-id").value = "";
  document.getElementById("expense-form-title").textContent = "Add Expense";
  document.getElementById("expense-cancel-edit").style.display = "none";
  document.getElementById("expense-submit-btn").textContent = "Save Expense";
  document.getElementById("expense-form").reset();
  document.getElementById("expense-date").value = todayIso();
  document.getElementById("expense-form-error").style.display = "none";
}

function startEdit(tx) {
  document.getElementById("expense-edit-id").value = tx.id;
  document.getElementById("expense-amount").value = Number(tx.amount);
  document.getElementById("expense-category").value = tx.category;
  document.getElementById("expense-method").value = tx.payment_method;
  document.getElementById("expense-date").value = tx.transaction_date;
  document.getElementById("expense-desc").value = tx.description;
  document.getElementById("expense-form-title").textContent = "Edit Expense";
  document.getElementById("expense-submit-btn").textContent = "Update Expense";
  document.getElementById("expense-cancel-edit").style.display = "inline-flex";
}

async function loadExpenses() {
  const container = document.getElementById("expense-table-container");
  container.innerHTML = `<div class="loading-state">Loading expense records...</div>`;

  const [sortBy, sortOrder] = document.getElementById("exp-sort").value.split(":");
  const params = new URLSearchParams({
    type: "expense",
    page_size: "100",
    sort_by: sortBy,
    sort_order: sortOrder,
  });

  const search = document.getElementById("exp-search").value.trim();
  const cat = document.getElementById("exp-filter-cat").value;
  const start = document.getElementById("exp-start").value;
  const end = document.getElementById("exp-end").value;

  if (search) params.set("search", search);
  if (cat) params.set("category", cat);
  if (start) params.set("start_date", start);
  if (end) params.set("end_date", end);

  try {
    const res = await apiRequest(`/api/transactions?${params.toString()}`);
    loadedItems = res.items;
    const sym = currentUser.currency_symbol || "₹";
    const total = loadedItems.reduce((acc, item) => acc + Number(item.amount), 0);
    document.getElementById("expense-total-display").textContent = formatCurrency(total, sym);

    if (loadedItems.length === 0) {
      container.innerHTML = `<div class="empty-state">No expenses match your filters. Log an expense using the form on the left.</div>`;
      return;
    }

    container.innerHTML = `
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Date</th>
              <th>Category</th>
              <th>Description</th>
              <th>Method</th>
              <th class="text-right">Amount</th>
              <th class="text-right">Actions</th>
            </tr>
          </thead>
          <tbody>
            ${loadedItems.map((tx) => `
              <tr>
                <td>${escapeHtml(formatDate(tx.transaction_date))}</td>
                <td><span class="badge badge-expense">${escapeHtml(tx.category)}</span></td>
                <td>${escapeHtml(tx.description)}</td>
                <td>${escapeHtml(tx.payment_method)}</td>
                <td class="text-right" style="font-weight:700;">${formatCurrency(tx.amount, sym)}</td>
                <td class="text-right" style="white-space:nowrap;">
                  <button type="button" class="btn btn-secondary btn-sm" data-edit-id="${tx.id}">Edit</button>
                  <button type="button" class="btn btn-danger btn-sm" data-del-id="${tx.id}">Delete</button>
                </td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      </div>
    `;

    container.querySelectorAll("[data-edit-id]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const tx = loadedItems.find((i) => i.id === Number(btn.dataset.editId));
        if (tx) startEdit(tx);
      });
    });

    container.querySelectorAll("[data-del-id]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const confirmed = await confirmAction(
          "Delete Expense",
          "Are you sure you want to delete this expense? Monthly budget utilization will update automatically.",
          "Delete"
        );
        if (!confirmed) return;
        try {
          await apiRequest(`/api/transactions/${btn.dataset.delId}`, { method: "DELETE" });
          showToast("Expense deleted", "success");
          await loadExpenses();
        } catch (err) {
          showToast(err.message || "Failed to delete expense", "error");
        }
      });
    });
  } catch (err) {
    container.innerHTML = `<div class="alert alert-danger">${escapeHtml(err.message)}</div>`;
  }
}

async function init() {
  currentUser = await requireAuth();
  initAppShell("expenses", currentUser);
  document.getElementById("expense-date").value = todayIso();

  const form = document.getElementById("expense-form");
  const errBox = document.getElementById("expense-form-error");
  const submitBtn = document.getElementById("expense-submit-btn");

  document.getElementById("expense-cancel-edit").addEventListener("click", resetForm);
  ["exp-search", "exp-filter-cat", "exp-start", "exp-end", "exp-sort"].forEach((id) => {
    const el = document.getElementById(id);
    el.addEventListener(id === "exp-search" ? "input" : "change", loadExpenses);
  });

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    errBox.style.display = "none";

    const editId = document.getElementById("expense-edit-id").value;
    const amount = Number(document.getElementById("expense-amount").value);
    const category = document.getElementById("expense-category").value;
    const payment_method = document.getElementById("expense-method").value;
    const transaction_date = document.getElementById("expense-date").value;
    const description = document.getElementById("expense-desc").value.trim();

    if (!(amount > 0) || !transaction_date || !description) {
      errBox.textContent = "Please enter a valid positive amount, date, and description.";
      errBox.style.display = "block";
      return;
    }

    setButtonLoading(submitBtn, true, editId ? "Updating..." : "Saving...");
    try {
      const payload = { type: "expense", amount, category, payment_method, transaction_date, description };
      if (editId) {
        await apiRequest(`/api/transactions/${editId}`, { method: "PUT", body: payload });
        showToast("Expense updated", "success");
      } else {
        await apiRequest("/api/transactions", { method: "POST", body: payload });
        showToast("Expense added", "success");
      }
      resetForm();
      await loadExpenses();
    } catch (err) {
      errBox.textContent = err.message || "Could not save expense.";
      errBox.style.display = "block";
    } finally {
      setButtonLoading(submitBtn, false);
    }
  });

  await loadExpenses();
}

init();
