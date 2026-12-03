/* ==========================================================================
   LIFEOS ORBIT — GLOBAL SHELL INTERACTIONS
   ========================================================================== */

(function () {
  const shell = document.getElementById("lifeos-shell");
  const collapseBtn = document.getElementById("sidebar-collapse-btn");
  const mobileMenuBtn = document.getElementById("mobile-menu-btn");
  const backdrop = document.getElementById("sidebar-backdrop");
  const themeToggleBtn = document.getElementById("theme-toggle-btn");

  const searchInput = document.getElementById("global-search-input");
  const searchDropdown = document.getElementById("search-results-dropdown");

  const notifBtn = document.getElementById("notif-btn");
  const notifPopover = document.getElementById("notif-popover");
  const notifBadge = document.getElementById("notif-badge");
  const notifList = document.getElementById("notif-list");
  const markReadBtn = document.getElementById("mark-notifs-read");

  const profileBtn = document.getElementById("profile-btn");
  const profilePopover = document.getElementById("profile-popover");
  const logoutBtn = document.getElementById("logout-btn");

  window.showToast = function (message) {
    const container = document.getElementById("toast-container");
    if (!container) return;
    const toast = document.createElement("div");
    toast.className = "toast";
    toast.textContent = message;
    container.appendChild(toast);
    setTimeout(() => {
      toast.remove();
    }, 3200);
  };

  // Sidebar collapse (desktop)
  if (collapseBtn && shell) {
    collapseBtn.addEventListener("click", async () => {
      const collapsed = shell.classList.toggle("sidebar-collapsed");
      const state = collapsed ? "collapsed" : "open";
      try {
        await fetch("/api/preferences/sidebar", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ sidebar_state: state }),
        });
      } catch (_) {}
    });
  }

  // Mobile slide-out sidebar
  if (mobileMenuBtn && shell) {
    mobileMenuBtn.addEventListener("click", () => {
      shell.classList.toggle("mobile-sidebar-open");
    });
  }

  if (backdrop && shell) {
    backdrop.addEventListener("click", () => {
      shell.classList.remove("mobile-sidebar-open");
    });
  }

  // Theme switch (Light / Dark)
  if (themeToggleBtn) {
    themeToggleBtn.addEventListener("click", async () => {
      const html = document.documentElement;
      const next = html.getAttribute("data-theme") === "dark" ? "light" : "dark";
      html.setAttribute("data-theme", next);
      localStorage.setItem("lifeos_theme", next);
      window.showToast(`Switched to ${next} mode`);
      try {
        await fetch("/api/preferences/theme", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ theme: next }),
        });
      } catch (_) {}
    });
  }

  // Global Search
  let searchTimer = null;
  if (searchInput && searchDropdown) {
    searchInput.addEventListener("input", () => {
      clearTimeout(searchTimer);
      const q = searchInput.value.trim();
      if (!q) {
        searchDropdown.classList.remove("open");
        searchDropdown.innerHTML = "";
        return;
      }
      searchTimer = setTimeout(async () => {
        try {
          const res = await fetch(`/api/search?q=${encodeURIComponent(q)}`);
          if (!res.ok) return;
          const data = await res.json();
          if (!data.results.length) {
            searchDropdown.innerHTML =
              '<div class="search-result-item"><span class="search-result-sub">No matching modules found.</span></div>';
          } else {
            searchDropdown.innerHTML = data.results
              .map(
                (item) => `
                <a class="search-result-item" href="${item.route}">
                  <span class="search-result-title">${item.title}</span>
                  <span class="search-result-sub">${item.subtitle}</span>
                </a>`
              )
              .join("");
          }
          searchDropdown.classList.add("open");
        } catch (_) {}
      }, 180);
    });
  }

  // Notifications
  async function loadNotifications() {
    if (!notifList || !notifBadge) return;
    try {
      const res = await fetch("/api/notifications");
      if (!res.ok) return;
      const data = await res.json();
      if (data.unread_count > 0) {
        notifBadge.textContent = data.unread_count;
        notifBadge.classList.add("visible");
      } else {
        notifBadge.classList.remove("visible");
      }

      if (!data.notifications.length) {
        notifList.innerHTML =
          '<p style="font-size:13px;color:var(--text-muted);margin:8px 0;">No notifications yet.</p>';
      } else {
        notifList.innerHTML = data.notifications
          .map(
            (n) => `
            <div style="padding:8px;border-radius:8px;margin-bottom:6px;background:${
              n.is_read ? "transparent" : "var(--brand-soft)"
            }">
              <div style="font-size:13px;font-weight:600;">${n.title}</div>
              <div style="font-size:12px;color:var(--text-muted);margin-top:2px;">${n.message}</div>
            </div>`
          )
          .join("");
      }
    } catch (_) {}
  }

  if (notifBtn && notifPopover) {
    loadNotifications();
    notifBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      profilePopover && profilePopover.classList.remove("open");
      notifPopover.classList.toggle("open");
    });
  }

  if (markReadBtn) {
    markReadBtn.addEventListener("click", async () => {
      try {
        await fetch("/api/notifications/read", { method: "POST" });
        await loadNotifications();
        window.showToast("Notifications marked as read");
      } catch (_) {}
    });
  }

  // Profile popover
  if (profileBtn && profilePopover) {
    profileBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      notifPopover && notifPopover.classList.remove("open");
      profilePopover.classList.toggle("open");
    });
  }

  // Sign out (Topbar + Sidebar)
  async function performLogout() {
    const res = await fetch("/api/auth/logout", { method: "POST" });
    const data = await res.json();
    window.location.href = data.redirect || "/login";
  }

  if (logoutBtn) logoutBtn.addEventListener("click", performLogout);
  const sidebarLogoutBtn = document.getElementById("sidebar-logout-btn");
  if (sidebarLogoutBtn) sidebarLogoutBtn.addEventListener("click", performLogout);

  // Close popovers on outside click
  document.addEventListener("click", (e) => {
    if (searchDropdown && !searchDropdown.contains(e.target) && e.target !== searchInput) {
      searchDropdown.classList.remove("open");
    }
    if (notifPopover && !notifPopover.contains(e.target) && !notifBtn.contains(e.target)) {
      notifPopover.classList.remove("open");
    }
    if (profilePopover && !profilePopover.contains(e.target) && !profileBtn.contains(e.target)) {
      profilePopover.classList.remove("open");
    }
    document.querySelectorAll(".lselect-wrap.open").forEach((w) => {
      if (!w.contains(e.target)) {
        w.classList.remove("open");
        const panel = w.closest(".card, .fb-glass-panel");
        if (panel) panel.classList.remove("has-open-select");
      }
    });
  });

  // Upgrade native <select> elements into sleek modern LifeOS dropdowns
  window.initLifeosSelects = function (root = document) {
    root.querySelectorAll("select:not([data-lselect-ready])").forEach((sel) => {
      sel.dataset.lselectReady = "1";
      const wrap = document.createElement("div");
      wrap.className = "lselect-wrap";
      if (sel.style.width === "auto" || sel.classList.contains("ac-chip-select") || sel.classList.contains("doc-filter-select") || sel.classList.contains("lia-pill-btn")) {
        wrap.style.width = "auto";
      }

      const trigger = document.createElement("button");
      trigger.type = "button";
      trigger.className = "lselect-trigger";
      const triggerText = document.createElement("span");
      triggerText.style.overflow = "hidden";
      triggerText.style.textOverflow = "ellipsis";
      triggerText.style.whiteSpace = "nowrap";

      const chev = document.createElementNS("http://www.w3.org/2000/svg", "svg");
      chev.setAttribute("width", "14");
      chev.setAttribute("height", "14");
      chev.setAttribute("viewBox", "0 0 24 24");
      chev.setAttribute("fill", "none");
      chev.setAttribute("stroke", "currentColor");
      chev.setAttribute("stroke-width", "2.2");
      chev.classList.add("lselect-chevron");
      chev.innerHTML = '<polyline points="6 9 12 15 18 9"/>';

      trigger.appendChild(triggerText);
      trigger.appendChild(chev);

      const menu = document.createElement("div");
      menu.className = "lselect-menu";

      function syncOptions() {
        const selectedOpt = sel.options[sel.selectedIndex];
        triggerText.textContent = selectedOpt ? selectedOpt.textContent : "";
        menu.innerHTML = "";
        Array.from(sel.options).forEach((opt, idx) => {
          const item = document.createElement("button");
          item.type = "button";
          item.className = "lselect-option" + (idx === sel.selectedIndex ? " selected" : "");
          item.innerHTML = `<span style="width:7px;height:7px;border-radius:50%;background:${idx === sel.selectedIndex ? "currentColor" : "var(--border-color)"};flex-shrink:0;"></span><span>${opt.textContent}</span>`;
          item.addEventListener("click", () => {
            sel.selectedIndex = idx;
            sel.dispatchEvent(new Event("change", { bubbles: true }));
            wrap.classList.remove("open");
            const panel = wrap.closest(".card, .fb-glass-panel");
            if (panel) panel.classList.remove("has-open-select");
            syncOptions();
          });
          menu.appendChild(item);
        });
      }

      syncOptions();
      sel.addEventListener("change", syncOptions);

      // Observe dynamic option additions (e.g., LIA Use Document list)
      const mo = new MutationObserver(syncOptions);
      mo.observe(sel, { childList: true });

      trigger.addEventListener("click", (e) => {
        e.stopPropagation();
        const isOpen = wrap.classList.contains("open");
        document.querySelectorAll(".lselect-wrap.open").forEach((w) => {
          w.classList.remove("open");
          const p = w.closest(".card, .fb-glass-panel");
          if (p) p.classList.remove("has-open-select");
        });
        if (!isOpen) {
          wrap.classList.add("open");
          const panel = wrap.closest(".card, .fb-glass-panel");
          if (panel) panel.classList.add("has-open-select");
        }
      });

      sel.style.display = "none";
      sel.parentNode.insertBefore(wrap, sel);
      wrap.appendChild(sel);
      wrap.appendChild(trigger);
      wrap.appendChild(menu);
    });
  };

  window.initLifeosSelects();
})();
