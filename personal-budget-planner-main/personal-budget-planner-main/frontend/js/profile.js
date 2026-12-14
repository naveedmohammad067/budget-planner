import { apiRequest } from "./api.js";
import { requireAuth } from "./auth.js";
import { initAppShell } from "./layout.js";
import { formatDate, setButtonLoading, showToast } from "./utils.js";

let currentUser = null;

function populateProfileFields(user) {
  document.getElementById("prof-email").value = user.email;
  document.getElementById("prof-name").value = user.name;
  document.getElementById("prof-currency").value = user.currency_symbol || "₹";
  document.getElementById("prof-created").textContent = formatDate(user.created_at);
}

async function init() {
  currentUser = await requireAuth();
  initAppShell("profile", currentUser);
  populateProfileFields(currentUser);

  const profForm = document.getElementById("profile-form");
  const profErr = document.getElementById("profile-error");
  const profBtn = document.getElementById("prof-save-btn");

  profForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    profErr.style.display = "none";

    const name = document.getElementById("prof-name").value.trim();
    const currency_symbol = document.getElementById("prof-currency").value;

    if (name.length < 2) {
      profErr.textContent = "Name must be at least 2 characters.";
      profErr.style.display = "block";
      return;
    }

    setButtonLoading(profBtn, true, "Saving...");
    try {
      const updated = await apiRequest("/api/auth/profile", {
        method: "PUT",
        body: { name, currency_symbol },
      });
      currentUser = updated;
      initAppShell("profile", currentUser);
      populateProfileFields(currentUser);
      showToast("Profile updated", "success");
    } catch (err) {
      profErr.textContent = err.message || "Could not update profile.";
      profErr.style.display = "block";
    } finally {
      setButtonLoading(profBtn, false);
    }
  });

  const pwForm = document.getElementById("password-form");
  const pwErr = document.getElementById("pw-error");
  const pwBtn = document.getElementById("pw-save-btn");

  pwForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    pwErr.style.display = "none";

    const current_password = document.getElementById("pw-current").value;
    const new_password = document.getElementById("pw-new").value;
    const confirm_password = document.getElementById("pw-confirm").value;

    if (new_password !== confirm_password) {
      pwErr.textContent = "New passwords do not match.";
      pwErr.style.display = "block";
      return;
    }

    setButtonLoading(pwBtn, true, "Updating...");
    try {
      await apiRequest("/api/auth/password", {
        method: "PUT",
        body: { current_password, new_password },
      });
      pwForm.reset();
      showToast("Password changed successfully", "success");
    } catch (err) {
      pwErr.textContent = err.message || "Could not update password.";
      pwErr.style.display = "block";
    } finally {
      setButtonLoading(pwBtn, false);
    }
  });
}

init();
