/* ==========================================================================
   LIFEOS ORBIT — FOCUS BLOOM TIMER & CONTINUOUS PLANT GROWTH
   ========================================================================== */

(function () {
  const taskInput = document.getElementById("fb-task-input");
  const durationSelect = document.getElementById("fb-duration-select");
  const timerDisplay = document.getElementById("fb-timer-display");
  const targetDisplay = document.getElementById("fb-target-display");
  const progressCircle = document.getElementById("fb-progress-circle");

  const startBtn = document.getElementById("fb-start-btn");
  const playIcon = document.getElementById("fb-play-icon");
  const restartBtn = document.getElementById("fb-restart-btn");
  const endBtn = document.getElementById("fb-end-btn");

  const pctVal = document.getElementById("fb-pct-val");
  const focusedVal = document.getElementById("fb-focused-val");
  const interruptVal = document.getElementById("fb-interrupt-val");
  const stageVal = document.getElementById("fb-stage-val");
  const miniCircle = document.getElementById("fb-mini-circle");
  const miniTarget = document.getElementById("fb-mini-target");
  const linearFill = document.getElementById("fb-linear-fill");
  const startLabel = document.getElementById("fb-start-label");
  const historyModal = document.getElementById("fb-history-modal");
  const historyRows = document.getElementById("fb-history-rows");

  document.getElementById("fb-view-history-btn")?.addEventListener("click", () => historyModal?.classList.add("open"));
  document.getElementById("fb-history-close")?.addEventListener("click", () => historyModal?.classList.remove("open"));
  historyModal?.addEventListener("click", (e) => { if (e.target === historyModal) historyModal.classList.remove("open"); });

  const quotes = [
    '💡 “A focused mind can do amazing things.”',
    '🌱 “Small daily focus sessions build mastery.”',
    '⏱️ “Stay present for this block; everything else can wait.”',
    '✨ “Consistency beats intensity every time.”',
    '🎯 “Finish one meaningful task before switching.”',
  ];
  let quoteIdx = 0;

  function renderQuote() {
    const qt = document.getElementById("fb-quote-text");
    const qi = document.getElementById("fb-q-idx");
    if (qt) qt.textContent = quotes[quoteIdx];
    if (qi) qi.textContent = `${quoteIdx + 1}/${quotes.length}`;
  }
  document.getElementById("fb-q-prev")?.addEventListener("click", () => {
    quoteIdx = (quoteIdx - 1 + quotes.length) % quotes.length;
    renderQuote();
  });
  document.getElementById("fb-q-next")?.addEventListener("click", () => {
    quoteIdx = (quoteIdx + 1) % quotes.length;
    renderQuote();
  });

  const stemEl = document.getElementById("plant-stem");
  const leafL = document.getElementById("plant-leaf-l");
  const leafR = document.getElementById("plant-leaf-r");
  const bloomEl = document.getElementById("plant-bloom");

  const completionCard = document.getElementById("fb-completion-card");
  const completionDetails = document.getElementById("fb-completion-details");
  const tasksList = document.getElementById("fb-tasks-list");
  const newTaskInput = document.getElementById("fb-new-task-input");
  const addTaskBtn = document.getElementById("fb-add-task-btn");

  let mode = "Focus Timer";
  let targetMins = 30;
  let elapsedSeconds = 0;
  let interruptions = 0;
  let running = false;
  let timerId = null;
  let audioCtx = null;
  let noiseNode = null;

  function fmtTime(sec) {
    const m = String(Math.floor(sec / 60)).padStart(2, "0");
    const s = String(sec % 60).padStart(2, "0");
    return `${m}:${s}`;
  }

  function updateVisuals() {
    const totalSec = targetMins * 60;
    const ratio = Math.min(1, elapsedSeconds / totalSec);
    const pct = Math.round(ratio * 100);

    timerDisplay.textContent = fmtTime(elapsedSeconds);
    targetDisplay.textContent = `of ${String(targetMins).padStart(2, "0")}:00`;
    progressCircle.style.strokeDashoffset = String(679 - 679 * ratio);
    if (miniCircle) miniCircle.style.strokeDashoffset = String(276 - 276 * ratio);
    if (miniTarget) miniTarget.textContent = `of ${targetMins} min`;
    if (linearFill) linearFill.style.width = `${pct}%`;

    pctVal.textContent = `${pct}%`;
    focusedVal.textContent = `${Math.floor(elapsedSeconds / 60)} min`;
    interruptVal.textContent = String(interruptions);

    // Continuous growth of ONE living plant
    stemEl.style.transform = `scaleY(${Math.max(0.06, ratio)})`;
    leafL.style.transform = `scale(${ratio > 0.2 ? Math.min(1, (ratio - 0.2) / 0.35) : 0})`;
    leafR.style.transform = `scale(${ratio > 0.4 ? Math.min(1, (ratio - 0.4) / 0.35) : 0})`;
    bloomEl.style.transform = `scale(${ratio > 0.75 ? Math.min(1, (ratio - 0.75) / 0.25) : 0})`;

    let stage = "Seed";
    if (pct >= 90) stage = "Bloom";
    else if (pct >= 55) stage = "Sapling";
    else if (pct >= 20) stage = "Sprout";

    stageVal.textContent = stage;
  }

  function stopAudio() {
    if (noiseNode) {
      try { noiseNode.stop(); } catch (_) {}
      noiseNode = null;
    }
    if (audioCtx) {
      try { audioCtx.close(); } catch (_) {}
      audioCtx = null;
    }
  }

  function startAudioIfNeeded() {
    stopAudio();
    if (mode !== "White Noise" && mode !== "Ambient Sound") return;
    try {
      audioCtx = new (window.AudioContext || window.webkitAudioContext)();
      const bufferSize = audioCtx.sampleRate * 2;
      const buffer = audioCtx.createBuffer(1, bufferSize, audioCtx.sampleRate);
      const output = buffer.getChannelData(0);
      for (let i = 0; i < bufferSize; i++) {
        output[i] = (Math.random() * 2 - 1) * (mode === "White Noise" ? 0.03 : 0.015);
      }
      noiseNode = audioCtx.createBufferSource();
      noiseNode.buffer = buffer;
      noiseNode.loop = true;
      noiseNode.connect(audioCtx.destination);
      noiseNode.start();
    } catch (_) {}
  }

  function setPlayIcon(isPlaying) {
    playIcon.innerHTML = isPlaying
      ? '<rect x="6" y="4" width="4" height="16"/><rect x="14" y="4" width="4" height="16"/>'
      : '<polygon points="6 4 20 12 6 20 6 4"/>';
    if (startLabel) startLabel.textContent = isPlaying ? "Pause" : "Start";
  }

  startBtn.addEventListener("click", () => {
    if (running) {
      running = false;
      clearInterval(timerId);
      interruptions += 1;
      stopAudio();
      setPlayIcon(false);
      updateVisuals();
      return;
    }
    completionCard.style.display = "none";
    running = true;
    setPlayIcon(true);
    startAudioIfNeeded();
    timerId = setInterval(() => {
      elapsedSeconds += 1;
      updateVisuals();
      if (elapsedSeconds >= targetMins * 60) {
        finishSession();
      }
    }, 1000);
  });

  restartBtn.addEventListener("click", () => {
    running = false;
    clearInterval(timerId);
    stopAudio();
    elapsedSeconds = 0;
    interruptions = 0;
    setPlayIcon(false);
    completionCard.style.display = "none";
    updateVisuals();
  });

  async function finishSession() {
    running = false;
    clearInterval(timerId);
    stopAudio();
    setPlayIcon(false);

    if (elapsedSeconds < 5) {
      window.showToast("Focus for at least a few seconds before ending.");
      return;
    }

    const res = await fetch("/api/focus/sessions", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        task_title: taskInput.value.trim() || "Focus Session",
        mode,
        target_mins: targetMins,
        focused_seconds: elapsedSeconds,
        interruptions,
      }),
    });
    const data = await res.json();
    if (res.ok) {
      const s = data.summary;
      completionCard.style.display = "block";
      completionDetails.innerHTML = `
        <strong>Task:</strong> ${s.task}<br/>
        <strong>Selected Duration:</strong> ${s.selected_duration} &nbsp;|&nbsp;
        <strong>Actual Focused:</strong> ${s.actual_focused}<br/>
        <strong>Interruptions:</strong> ${s.interruptions} &nbsp;|&nbsp;
        <strong>Focus Quality:</strong> ${s.focus_quality} &nbsp;|&nbsp;
        <strong>Growth:</strong> ${s.growth_stage}<br/>
        <strong>Recommended Next:</strong> ${s.recommended_next}`;
      loadSummary();
    }
  }

  endBtn.addEventListener("click", finishSession);

  durationSelect.addEventListener("change", () => {
    if (!running) {
      targetMins = Number(durationSelect.value);
      elapsedSeconds = 0;
      updateVisuals();
    }
  });

  document.querySelectorAll(".fb-mode-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".fb-mode-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      mode = btn.dataset.mode;
      if (running) startAudioIfNeeded();
    });
  });

  async function loadSummary() {
    const res = await fetch("/api/focus/summary");
    if (!res.ok) return;
    const data = await res.json();
    document.getElementById("ins-mins").textContent = `${data.insights.total_focused_mins} min`;
    document.getElementById("ins-sessions").textContent = data.insights.total_sessions;
    document.getElementById("ins-quality").textContent = `${data.insights.avg_quality}%`;
    document.getElementById("ins-growth").textContent = data.insights.total_growth;

    if (historyRows) {
      historyRows.innerHTML = data.sessions.length
        ? data.sessions
            .map(
              (s) => `
              <div style="padding:10px;border-radius:10px;background:var(--bg-subtle);display:flex;justify-content:space-between;align-items:center;">
                <div><strong>${s.task_title}</strong><div style="font-size:11.5px;color:var(--text-muted);">${s.mode} · ${Math.floor(s.focused_seconds / 60)}m · Quality ${s.quality_score}%</div></div>
                <span class="badge badge-brand">${s.growth_stage}</span>
              </div>`
            )
            .join("")
        : '<div style="color:var(--text-muted);">No sessions saved yet.</div>';
    }

    if (!data.tasks.length) {
      tasksList.innerHTML = '<div style="color:var(--text-muted);">No focus tasks yet. Add one above.</div>';
    } else {
      tasksList.innerHTML = data.tasks
        .map(
          (t) => `
          <div style="display:flex;align-items:center;justify-content:space-between;padding:8px 10px;border-radius:8px;background:var(--bg-subtle);">
            <span style="cursor:pointer;${t.is_done ? "text-decoration:line-through;color:var(--text-muted);" : ""}" data-pick-task="${t.title}">${t.title}</span>
            <span class="badge">${t.duration_mins}m</span>
          </div>`
        )
        .join("");
    }
  }

  tasksList.addEventListener("click", (e) => {
    const el = e.target.closest("[data-pick-task]");
    if (el) {
      taskInput.value = el.dataset.pickTask;
      window.showToast(`Selected task: ${el.dataset.pickTask}`);
    }
  });

  addTaskBtn.addEventListener("click", async () => {
    const title = newTaskInput.value.trim();
    if (!title) return;
    const res = await fetch("/api/compass/tasks", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title, duration_mins: targetMins }),
    });
    if (res.ok) {
      newTaskInput.value = "";
      loadSummary();
    }
  });

  updateVisuals();
  loadSummary();
})();
