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
  document.getElementById("income-edit-id").value = "";
  document.getElementById("income-form-title").textContent = "Add Income";
  document.getElementById("income-cancel-edit").style.display = "none";
  document.getElementById("income-submit-btn").textContent = "Save Income";
  document.getElementById("income-form").reset();
  document.getElementById("income-date").value = todayIso();
  document.getElementById("income-form-error").style.display = "none";
}

function startEdit(tx) {
  document.getElementById("income-edit-id").value = tx.id;
  document.getElementById("income-amount").value = Number(tx.amount);
  document.getElementById("income-category").value = tx.category;
  document.getElementById("income-source").value = tx.payment_method;
  document.getElementById("income-date").value = tx.transaction_date;
  document.getElementById("income-desc").value = tx.description;
  document.getElementById("income-form-title").textContent = "Edit Income";
  document.getElementById("income-submit-btn").textContent = "Update Income";
  document.getElementById("income-cancel-edit").style.display = "inline-flex";
}

async function loadIncomes() {
  const container = document.getElementById("income-table-container");
  container.innerHTML = `<div class="loading-state">Loading income records...</div>`;

  const params = new URLSearchParams({ type: "income", page_size: "100", sort_by: "date", sort_order: "desc" });
  const cat = document.getElementById("income-filter-cat").value;
  const search = document.getElementById("income-search").value.trim();
  if (cat) params.set("category", cat);
  if (search) params.set("search", search);

  try {
    const res = await apiRequest(`/api/transactions?${params.toString()}`);
    loadedItems = res.items;
    const sym = currentUser.currency_symbol || "₹";
    const total = loadedItems.reduce((acc, item) => acc + Number(item.amount), 0);
    document.getElementById("income-total-display").textContent = formatCurrency(total, sym);

    if (loadedItems.length === 0) {
      container.innerHTML = `<div class="empty-state">No income records match your current filter. Add your first income entry on the left.</div>`;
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
              <th>Source</th>
              <th class="text-right">Amount</th>
              <th class="text-right">Actions</th>
            </tr>
          </thead>
          <tbody>
            ${loadedItems.map((tx) => `
              <tr>
                <td>${escapeHtml(formatDate(tx.transaction_date))}</td>
                <td><span class="badge badge-income">${escapeHtml(tx.category)}</span></td>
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
          "Delete Income Record",
          "Are you sure you want to delete this income entry? This updates your dashboard balance immediately.",
          "Delete"
        );
        if (!confirmed) return;
        try {
          await apiRequest(`/api/transactions/${btn.dataset.delId}`, { method: "DELETE" });
          showToast("Income deleted", "success");
          await loadIncomes();
        } catch (err) {
          showToast(err.message || "Failed to delete income", "error");
        }
      });
    });
  } catch (err) {
    container.innerHTML = `<div class="alert alert-danger">${escapeHtml(err.message)}</div>`;
  }
}

async function init() {
  currentUser = await requireAuth();
  initAppShell("income", currentUser);
  document.getElementById("income-date").value = todayIso();

  const form = document.getElementById("income-form");
  const errBox = document.getElementById("income-form-error");
  const submitBtn = document.getElementById("income-submit-btn");

  document.getElementById("income-cancel-edit").addEventListener("click", resetForm);
  document.getElementById("income-filter-cat").addEventListener("change", loadIncomes);
  document.getElementById("income-search").addEventListener("input", loadIncomes);

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    errBox.style.display = "none";

    const editId = document.getElementById("income-edit-id").value;
    const amount = Number(document.getElementById("income-amount").value);
    const category = document.getElementById("income-category").value;
    const payment_method = document.getElementById("income-source").value.trim();
    const transaction_date = document.getElementById("income-date").value;
    const description = document.getElementById("income-desc").value.trim();

    if (!(amount > 0) || !payment_method || !transaction_date || !description) {
      errBox.textContent = "Please provide a valid positive amount, date, source, and description.";
      errBox.style.display = "block";
      return;
    }

    setButtonLoading(submitBtn, true, editId ? "Updating..." : "Saving...");
    try {
      const payload = { type: "income", amount, category, payment_method, transaction_date, description };
      if (editId) {
        await apiRequest(`/api/transactions/${editId}`, { method: "PUT", body: payload });
        showToast("Income updated successfully", "success");
      } else {
        await apiRequest("/api/transactions", { method: "POST", body: payload });
        showToast("Income added successfully", "success");
      }
      resetForm();
      await loadIncomes();
    } catch (err) {
      errBox.textContent = err.message || "Could not save income.";
      errBox.style.display = "block";
    } finally {
      setButtonLoading(submitBtn, false);
    }
  });

  await loadIncomes();
}

init();
