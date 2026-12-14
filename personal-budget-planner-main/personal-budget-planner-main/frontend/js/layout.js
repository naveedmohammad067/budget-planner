/* Shared sidebar shell and mobile navigation drawer */

import { logoutUser } from "./auth.js";
import { escapeHtml } from "./utils.js";

const NAV_ITEMS = [
  { href: "/dashboard", label: "Dashboard", key: "dashboard" },
  { href: "/income", label: "Income", key: "income" },
  { href: "/expenses", label: "Expenses", key: "expenses" },
  { href: "/budgets", label: "Budget Planner", key: "budgets" },
  { href: "/savings", label: "Savings Goals", key: "savings" },
  { href: "/transactions", label: "Transaction History", key: "transactions" },
  { href: "/analytics", label: "Financial Analytics", key: "analytics" },
  { href: "/chatbot", label: "Budget Buddy AI", key: "chatbot" },
  { href: "/profile", label: "Profile & Settings", key: "profile" },
];

export function initAppShell(activeKey, user) {
  const sidebar = document.getElementById("app-sidebar");
  const topbar = document.getElementById("mobile-topbar");
  const backdrop = document.getElementById("sidebar-backdrop");

  if (sidebar) {
    const navHtml = NAV_ITEMS.map((item) => {
      const cls = item.key === activeKey ? "nav-link active" : "nav-link";
      return `<a href="${item.href}" class="${cls}">${escapeHtml(item.label)}</a>`;
    }).join("");

    sidebar.innerHTML = `
      <div class="sidebar-brand">
        <span class="brand-mark">₹</span>
        <div class="brand-text">
          <span class="brand-title">BudgetWise</span>
          <span class="brand-subtitle">Personal Finance</span>
        </div>
      </div>
      <nav class="sidebar-nav" aria-label="Main Navigation">
        ${navHtml}
      </nav>
      <div class="sidebar-footer">
        <div class="user-pill" title="${escapeHtml(user.email)}">${escapeHtml(user.name)}</div>
        <button type="button" id="sidebar-logout-btn" class="btn btn-accent btn-sm">Logout</button>
      </div>
    `;

    document.getElementById("sidebar-logout-btn").addEventListener("click", logoutUser);
  }

  if (topbar) {
    topbar.innerHTML = `
      <span style="font-weight: 700;">BudgetWise</span>
      <button type="button" class="mobile-menu-btn" id="mobile-menu-toggle" aria-label="Toggle Menu">Menu</button>
    `;
    const toggleBtn = document.getElementById("mobile-menu-toggle");
    const closeDrawer = () => {
      sidebar?.classList.remove("open");
      backdrop?.classList.remove("open");
    };
    toggleBtn.addEventListener("click", () => {
      sidebar?.classList.toggle("open");
      backdrop?.classList.toggle("open");
    });
    backdrop?.addEventListener("click", closeDrawer);
  }
}
