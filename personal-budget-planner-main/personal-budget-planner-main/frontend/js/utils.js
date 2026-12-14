/* Shared formatting, XSS escaping, toast, and confirmation modal utilities */

export function escapeHtml(value) {
  if (value === null || value === undefined) return "";
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

export function formatCurrency(amount, symbol = "₹") {
  const num = Number(amount || 0);
  const formatted = new Intl.NumberFormat("en-IN", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(Math.abs(num));
  return `${num < 0 ? "-" : ""}${symbol}${formatted}`;
}

export function formatDate(isoDate) {
  if (!isoDate) return "";
  const parts = String(isoDate).split("T")[0].split("-");
  if (parts.length !== 3) return String(isoDate);
  const dt = new Date(Number(parts[0]), Number(parts[1]) - 1, Number(parts[2]));
  return dt.toLocaleDateString("en-IN", { day: "2-digit", month: "short", year: "numeric" });
}

export function todayIso() {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, "0");
  const d = String(now.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

export function getMonthNames() {
  return [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
  ];
}

export function populateMonthYearSelects(monthSelect, yearSelect, selectedMonth, selectedYear) {
  const now = new Date();
  const mVal = selectedMonth || now.getMonth() + 1;
  const yVal = selectedYear || now.getFullYear();

  if (monthSelect) {
    monthSelect.innerHTML = getMonthNames()
      .map((name, idx) => `<option value="${idx + 1}" ${idx + 1 === mVal ? "selected" : ""}>${name}</option>`)
      .join("");
  }
  if (yearSelect) {
    const startYear = yVal - 4;
    const endYear = yVal + 1;
    let html = "";
    for (let y = endYear; y >= startYear; y -= 1) {
      html += `<option value="${y}" ${y === yVal ? "selected" : ""}>${y}</option>`;
    }
    yearSelect.innerHTML = html;
  }
}

export function showToast(message, type = "info") {
  let container = document.getElementById("toast-container");
  if (!container) {
    container = document.createElement("div");
    container.id = "toast-container";
    container.className = "toast-container";
    container.setAttribute("aria-live", "polite");
    document.body.appendChild(container);
  }
  const toast = document.createElement("div");
  toast.className = `toast ${type === "success" ? "toast-success" : type === "error" ? "toast-error" : ""}`;
  toast.textContent = message;
  container.appendChild(toast);
  setTimeout(() => {
    toast.remove();
  }, 3600);
}

export function confirmAction(title, message, confirmLabel = "Confirm") {
  return new Promise((resolve) => {
    let backdrop = document.getElementById("confirm-modal-backdrop");
    if (!backdrop) {
      backdrop = document.createElement("div");
      backdrop.id = "confirm-modal-backdrop";
      backdrop.className = "modal-backdrop";
      backdrop.setAttribute("role", "dialog");
      backdrop.setAttribute("aria-modal", "true");
      backdrop.innerHTML = `
        <div class="modal-dialog">
          <h3 id="confirm-modal-title"></h3>
          <p id="confirm-modal-message" style="color: var(--color-text-muted); margin-top: 0.5rem;"></p>
          <div class="modal-actions">
            <button type="button" class="btn btn-outline" id="confirm-modal-cancel">Cancel</button>
            <button type="button" class="btn btn-danger" id="confirm-modal-ok"></button>
          </div>
        </div>
      `;
      document.body.appendChild(backdrop);
    }

    const titleEl = document.getElementById("confirm-modal-title");
    const msgEl = document.getElementById("confirm-modal-message");
    const okBtn = document.getElementById("confirm-modal-ok");
    const cancelBtn = document.getElementById("confirm-modal-cancel");

    titleEl.textContent = title;
    msgEl.textContent = message;
    okBtn.textContent = confirmLabel;
    backdrop.classList.add("open");

    const cleanup = (result) => {
      backdrop.classList.remove("open");
      okBtn.replaceWith(okBtn.cloneNode(true));
      cancelBtn.replaceWith(cancelBtn.cloneNode(true));
      resolve(result);
    };

    document.getElementById("confirm-modal-ok").addEventListener("click", () => cleanup(true));
    document.getElementById("confirm-modal-cancel").addEventListener("click", () => cleanup(false));
  });
}

export function setButtonLoading(button, isLoading, loadingText = "Saving...") {
  if (!button) return;
  if (isLoading) {
    button.dataset.originalText = button.textContent;
    button.textContent = loadingText;
    button.disabled = true;
  } else {
    button.textContent = button.dataset.originalText || button.textContent;
    button.disabled = false;
  }
}
