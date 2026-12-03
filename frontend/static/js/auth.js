/* ==========================================================================
   LIFEOS ORBIT — AUTHENTICATION HANDLER
   ========================================================================== */

(function () {
  const form = document.getElementById("auth-form");
  const errorBox = document.getElementById("auth-error");
  const pwInput = document.getElementById("password");
  const togglePwBtn = document.getElementById("toggle-password-btn");
  const forgotBtn = document.getElementById("forgot-pw-btn");

  function showNotice(msg, type = "error") {
    if (!errorBox) return;
    errorBox.textContent = msg;
    errorBox.className = `auth-notice ${type}`;
  }

  if (togglePwBtn && pwInput) {
    togglePwBtn.addEventListener("click", () => {
      pwInput.type = pwInput.type === "password" ? "text" : "password";
    });
  }

  if (forgotBtn) {
    forgotBtn.addEventListener("click", () => {
      showNotice(
        "Local SQLite accounts do not use email reset yet. Register a new account via Sign Up or ask your team lead.",
        "info"
      );
    });
  }

  document.querySelectorAll("[data-oauth]").forEach((btn) => {
    btn.addEventListener("click", () => {
      showNotice(
        `${btn.dataset.oauth} OAuth is not configured for local offline mode. Please sign in or sign up with Email & Password.`,
        "info"
      );
    });
  });

  if (!form) return;

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    errorBox.className = "auth-notice";
    errorBox.textContent = "";

    const mode = form.dataset.mode;
    const endpoint = mode === "register" ? "/api/auth/register" : "/api/auth/login";

    const payload = {
      email: document.getElementById("email").value.trim(),
      password: pwInput.value,
    };

    if (mode === "register") {
      payload.full_name = document.getElementById("full_name").value.trim();
    }

    const submitBtn = form.querySelector('button[type="submit"]');
    const originalText = submitBtn.textContent;
    submitBtn.disabled = true;
    submitBtn.textContent = mode === "register" ? "Creating account..." : "Signing in...";

    try {
      const res = await fetch(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (!res.ok) {
        showNotice(data.error || "Something went wrong.", "error");
        submitBtn.disabled = false;
        submitBtn.textContent = originalText;
        return;
      }
      window.location.href = data.redirect || "/";
    } catch (_) {
      showNotice("Unable to connect to server. Please try again.", "error");
      submitBtn.disabled = false;
      submitBtn.textContent = originalText;
    }
  });
})();
