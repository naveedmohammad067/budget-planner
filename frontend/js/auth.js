/* Authentication guards and session helpers */

import { apiRequest, setStoredToken } from "./api.js";

export async function fetchCurrentUser() {
  return apiRequest("/api/auth/me");
}

export async function requireAuth() {
  try {
    const user = await fetchCurrentUser();
    window.__CURRENT_USER__ = user;
    return user;
  } catch (err) {
    setStoredToken(null);
    const next = encodeURIComponent(window.location.pathname);
    window.location.href = `/login?next=${next}`;
    throw err;
  }
}

export async function redirectIfAuthenticated() {
  try {
    await fetchCurrentUser();
    window.location.href = "/dashboard";
  } catch {
    // Not logged in; remain on login/register page
  }
}

export async function logoutUser() {
  try {
    await apiRequest("/api/auth/logout", { method: "POST" });
  } catch {
    // Ignore errors during logout cleanup
  } finally {
    setStoredToken(null);
    window.location.href = "/login";
  }
}
