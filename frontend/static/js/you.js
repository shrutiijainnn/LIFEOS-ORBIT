/* ==========================================================================
   LIFEOS ORBIT — YOU ("YOUR SPACE") INTERACTIVE LOGIC
   ========================================================================== */

(function () {
  let cachedData = null;
  let activeGoalCategory = "All";

  const profileEditor = document.getElementById("you-profile-editor");
  const bioEditor = document.getElementById("you-bio-editor");
  const bioView = document.getElementById("you-bio-view");
  const goalForm = document.getElementById("you-add-goal-form");
  const skillForm = document.getElementById("you-add-skill-form");

  const skillColors = ["#3b82f6", "#8b5cf6", "#10b981", "#f59e0b", "#06b6d4", "#ec4899"];

  document.getElementById("you-edit-profile-btn").addEventListener("click", () => {
    profileEditor.style.display = profileEditor.style.display === "none" ? "block" : "none";
  });

  document.getElementById("you-edit-bio-btn").addEventListener("click", () => {
    const open = bioEditor.style.display === "none";
    bioEditor.style.display = open ? "block" : "none";
    bioView.style.display = open ? "none" : "block";
  });

  document.getElementById("you-toggle-goal-form").addEventListener("click", () => {
    goalForm.style.display = goalForm.style.display === "none" ? "block" : "none";
  });

  document.getElementById("you-toggle-skill-form").addEventListener("click", () => {
    skillForm.style.display = skillForm.style.display === "none" ? "flex" : "none";
  });

  async function saveProfileFields() {
    await fetch("/api/you/profile", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        headline: document.getElementById("you-headline-input").value,
        bio: document.getElementById("you-bio-input").value,
        tags: document.getElementById("you-tags-input").value,
      }),
    });
    profileEditor.style.display = "none";
    bioEditor.style.display = "none";
    bioView.style.display = "block";
    window.showToast("Profile updated");
    loadYou();
  }

  document.getElementById("you-save-profile-btn").addEventListener("click", saveProfileFields);
  document.getElementById("you-save-bio-btn").addEventListener("click", saveProfileFields);

  document.getElementById("you-save-goal-btn").addEventListener("click", async () => {
    const title = document.getElementById("you-goal-title").value.trim();
    if (!title) return;
    await fetch("/api/compass/goals", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        title,
        category: document.getElementById("you-goal-cat").value,
        due_date: document.getElementById("you-goal-due").value.trim() || "Ongoing",
        progress: 10,
      }),
    });
    document.getElementById("you-goal-title").value = "";
    goalForm.style.display = "none";
    loadYou();
  });

  document.getElementById("you-add-skill-btn").addEventListener("click", async () => {
    const name = document.getElementById("you-skill-name").value.trim();
    if (!name) return;
    await fetch("/api/you/skills", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        name,
        proficiency: Number(document.getElementById("you-skill-pct").value || 50),
      }),
    });
    document.getElementById("you-skill-name").value = "";
    skillForm.style.display = "none";
    loadYou();
  });

  document.querySelectorAll("[data-goal-cat]").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("[data-goal-cat]").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      activeGoalCategory = btn.dataset.goalCat;
      renderGoals();
    });
  });

  function renderGoals() {
    if (!cachedData) return;
    const listEl = document.getElementById("you-goals-list");
    const filtered =
      activeGoalCategory === "All"
        ? cachedData.goals
        : cachedData.goals.filter((g) => g.category.toLowerCase().includes(activeGoalCategory.toLowerCase()));

    if (!filtered.length) {
      listEl.innerHTML =
        '<div class="empty-state" style="padding:20px;"><div class="empty-state-title">No goals in this category</div><p class="empty-state-desc">Click + Add Goal above to create one.</p></div>';
      return;
    }

    listEl.innerHTML = filtered
      .map(
        (g) => `
        <div class="you-goal-row">
          <div style="flex:1;min-width:0;">
            <div style="font-size:13px;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${g.title}</div>
            <div style="display:flex;align-items:center;gap:8px;margin-top:5px;">
              <div class="you-progress-track"><div class="you-progress-fill" style="width:${g.progress}%;"></div></div>
              <span style="font-size:11.5px;font-weight:700;">${g.progress}%</span>
            </div>
          </div>
          <span style="font-size:11px;color:var(--text-muted);white-space:nowrap;">Due: ${g.due_date}</span>
        </div>`
      )
      .join("");
  }

  async function loadYou() {
    const res = await fetch("/api/you/overview");
    if (!res.ok) return;
    const data = await res.json();
    cachedData = data;

    const headline = data.profile.headline || "Student | AI Enthusiast";
    const bio = data.profile.bio || "";
    const tags = (data.profile.tags || "Student,Tech,Creative")
      .split(",")
      .map((t) => t.trim())
      .filter(Boolean);

    document.getElementById("you-headline-view").textContent = headline;
    document.getElementById("you-headline-input").value = headline;
    document.getElementById("you-tags-input").value = tags.join(", ");
    document.getElementById("you-tags-view").innerHTML = tags
      .map((t) => `<span class="you-tag-pill">${t}</span>`)
      .join("");

    document.getElementById("you-bio-input").value = bio;
    bioView.textContent = bio || "Click edit (✎) to add a short introduction about your studies, interests, and goals.";

    document.getElementById("qi-goals").textContent = data.quick_info.active_goals;
    document.getElementById("qi-docs").textContent = data.quick_info.documents;
    document.getElementById("qi-skills").textContent = data.quick_info.skills;
    document.getElementById("qi-insights").textContent = data.quick_info.insights_ready;

    renderGoals();

    const skillsEl = document.getElementById("you-skills-list");
    skillsEl.innerHTML = data.skills.length
      ? data.skills
          .map((s, idx) => {
            const color = skillColors[idx % skillColors.length];
            return `
              <div class="you-skill-row">
                <div class="you-mini-icon" style="width:28px;height:28px;background:${color}22;color:${color};font-size:11px;font-weight:800;">${s.name[0].toUpperCase()}</div>
                <span style="font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${s.name}</span>
                <div class="you-progress-track"><div class="you-progress-fill" style="width:${s.proficiency}%;background:${color};"></div></div>
                <span style="font-size:12px;font-weight:700;text-align:right;">${s.proficiency}%</span>
                <button type="button" class="you-icon-edit" data-del-skill="${s.id}" title="Remove">×</button>
              </div>`;
          })
          .join("")
      : '<div class="empty-state" style="padding:20px;"><div class="empty-state-title">No skills added yet</div><p class="empty-state-desc">Click + Add Skill to track your proficiency.</p></div>';

    const docsEl = document.getElementById("you-docs-list");
    docsEl.innerHTML = data.documents.length
      ? data.documents
          .map(
            (d) => `
            <a href="/module/document-intelligence" class="you-doc-row">
              <div style="display:flex;align-items:center;gap:10px;min-width:0;">
                <span class="badge badge-brand">${d.file_type.toUpperCase()}</span>
                <span style="font-size:13px;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${d.filename}</span>
              </div>
              <span class="modern-arrow-orb" style="width:26px;height:26px;" aria-hidden="true"><svg width="12" height="12" viewBox="0 0 24 24" fill="none"><path d="M5 12h13M13 6l6 6-6 6" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg></span>
            </a>`
          )
          .join("")
      : '<div class="empty-state" style="padding:20px;"><div class="empty-state-title">No documents yet</div><p class="empty-state-desc">Upload files in Document Intelligence.</p></div>';

    const actEl = document.getElementById("you-activity-list");
    actEl.innerHTML = data.activity.length
      ? data.activity
          .map(
            (a) => `
            <div class="you-doc-row">
              <span style="font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${a.summary}</span>
              <span class="badge">${a.module_slug}</span>
            </div>`
          )
          .join("")
      : '<span style="font-size:13px;color:var(--text-muted);">No recent activity yet.</span>';

    const insEl = document.getElementById("you-insights-list");
    insEl.innerHTML = (data.insights || [])
      .map(
        (ins) => `
        <div class="you-insight-row">
          <div class="you-mini-icon accent-${ins.tone} module-icon-box">✦</div>
          <div style="font-size:12.5px;line-height:1.45;">
            <strong style="display:block;color:var(--text-primary);">${ins.title}</strong>
            <span style="color:var(--text-muted);">${ins.detail}</span>
          </div>
        </div>`
      )
      .join("");

    const tasksEl = document.getElementById("you-tasks-list");
    tasksEl.innerHTML = data.tasks.length
      ? data.tasks
          .map(
            (t) => `
            <div class="you-task-row">
              <label style="display:flex;align-items:center;gap:8px;cursor:pointer;${t.is_done ? "text-decoration:line-through;color:var(--text-muted);" : ""}">
                <input type="checkbox" ${t.is_done ? "checked" : ""} data-task-toggle="${t.id}" />
                <span>${t.title}</span>
              </label>
              <span style="font-size:11.5px;color:var(--text-muted);">${t.due_label}</span>
            </div>`
          )
          .join("")
      : '<span style="font-size:13px;color:var(--text-muted);">No pending tasks yet.</span>';
  }

  document.getElementById("you-skills-list").addEventListener("click", async (e) => {
    const del = e.target.closest("[data-del-skill]");
    if (del) {
      await fetch(`/api/you/skills/${del.dataset.delSkill}`, { method: "DELETE" });
      loadYou();
    }
  });

  document.getElementById("you-tasks-list").addEventListener("change", async (e) => {
    if (e.target.dataset.taskToggle) {
      await fetch(`/api/compass/tasks/${e.target.dataset.taskToggle}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ is_done: e.target.checked }),
      });
      loadYou();
    }
  });

  loadYou();
})();
