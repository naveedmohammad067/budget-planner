/* Fetch API wrapper for FastAPI backend */

const API_BASE = "";

export function getStoredToken() {
  return sessionStorage.getItem("budget_planner_jwt");
}

export function setStoredToken(token) {
  if (token) {
    sessionStorage.setItem("budget_planner_jwt", token);
  } else {
    sessionStorage.removeItem("budget_planner_jwt");
  }
}

export async function apiRequest(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  if (options.body && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }

  const token = getStoredToken();
  if (token && !headers["Authorization"]) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE}${path}`, {
    method: options.method || "GET",
    headers,
    body: options.body ? JSON.stringify(options.body) : undefined,
    credentials: "include",
  });

  const text = await response.text();
  let data = null;
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = { detail: text };
    }
  }

  if (!response.ok) {
    let message = (data && data.detail) || `Request failed (${response.status})`;
    if (data && Array.isArray(data.errors) && data.errors.length > 0) {
      message = data.errors.map((e) => `${e.field}: ${e.message}`).join("; ");
    }
    const err = new Error(message);
    err.status = response.status;
    err.data = data;
    throw err;
  }

  return data;
}
