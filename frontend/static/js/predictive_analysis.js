/* ==========================================================================
   LIFEOS ORBIT — PREDICTIVE ANALYSIS CLIENT LOGIC
   ========================================================================== */

(function () {
  const predType = document.getElementById("pa-prediction-type");
  const targetColInput = document.getElementById("pa-target-col");
  const goalText = document.getElementById("pa-goal-text");
  const dropzone = document.getElementById("pa-dropzone");
  const fileInput = document.getElementById("pa-file-input");
  const browseBtn = document.getElementById("pa-browse-btn");
  const sampleSelect = document.getElementById("pa-sample-select");
  const loadSampleBtn = document.getElementById("pa-load-sample-btn");
  const analyzeBtn = document.getElementById("pa-analyze-btn");
  const selectedBadge = document.getElementById("pa-selected-dataset-badge");

  const emptyResults = document.getElementById("pa-empty-results");
  const resultsPanel = document.getElementById("pa-results-panel");
  const taskBadge = document.getElementById("pa-task-badge");
  const profileLine = document.getElementById("pa-profile-line");
  const metricsGrid = document.getElementById("pa-metrics-grid");
  const comparisonTable = document.getElementById("pa-comparison-table");
  const explanationBox = document.getElementById("pa-explanation-box");

  const whatifInputs = document.getElementById("pa-whatif-inputs");
  const whatifBtn = document.getElementById("pa-whatif-btn");
  const whatifResult = document.getElementById("pa-whatif-result");
  const historyList = document.getElementById("pa-history-list");

  let selectedFile = null;
  let selectedSampleKey = "";
  let lastRunState = null;

  const selectedTypePill = document.getElementById("pa-selected-type-pill");
  const goalCount = document.getElementById("pa-goal-count");
  const aiSuggestBtn = document.getElementById("pa-ai-suggest-btn");

  predType.addEventListener("change", () => {
    if (selectedTypePill) selectedTypePill.textContent = predType.value;
  });

  goalText.addEventListener("input", () => {
    if (goalCount) goalCount.textContent = `${goalText.value.length}/300`;
  });

  if (aiSuggestBtn) {
    aiSuggestBtn.addEventListener("click", () => {
      predType.value = "Study Performance";
      predType.dispatchEvent(new Event("change"));
      goalText.value = "I want to predict my exam score based on daily study hours, sleep, and practice tests.";
      goalText.dispatchEvent(new Event("input"));
      sampleSelect.value = "study_performance";
      sampleSelect.dispatchEvent(new Event("change"));
      selectedSampleKey = "study_performance";
      selectedFile = null;
      selectedBadge.textContent = "Sample: Study Performance";
      window.showToast("Suggested Study Performance goal & sample dataset!");
    });
  }

  function setStepPill(step) {
    ["upload", "analyze", "predict", "insights"].forEach((s, idx) => {
      const el = document.getElementById(`pill-${s}`);
      if (el) el.classList.toggle("active", idx <= step);
    });
  }

  browseBtn.addEventListener("click", () => fileInput.click());
  fileInput.addEventListener("change", () => {
    if (fileInput.files.length) {
      selectedFile = fileInput.files[0];
      selectedSampleKey = "";
      selectedBadge.textContent = `File: ${selectedFile.name}`;
      setStepPill(1);
    }
  });

  dropzone.addEventListener("dragover", (e) => {
    e.preventDefault();
    dropzone.classList.add("drag-over");
  });
  dropzone.addEventListener("dragleave", () => dropzone.classList.remove("drag-over"));
  dropzone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropzone.classList.remove("drag-over");
    if (e.dataTransfer.files.length) {
      selectedFile = e.dataTransfer.files[0];
      selectedSampleKey = "";
      selectedBadge.textContent = `File: ${selectedFile.name}`;
      setStepPill(1);
    }
  });

  loadSampleBtn.addEventListener("click", () => {
    const val = sampleSelect.value;
    if (!val) {
      window.showToast("Please choose a sample dataset first.");
      return;
    }
    selectedSampleKey = val;
    selectedFile = null;
    selectedBadge.textContent = `Sample: ${sampleSelect.options[sampleSelect.selectedIndex].text}`;
    setStepPill(1);
    window.showToast("Sample dataset selected. Click Analyze My Data.");
  });

  document.querySelectorAll(".popular-type-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      predType.value = btn.dataset.type;
      sampleSelect.value = btn.dataset.sample;
      selectedSampleKey = btn.dataset.sample;
      selectedFile = null;
      selectedBadge.textContent = `Sample: ${btn.dataset.type}`;
      setStepPill(1);
    });
  });

  analyzeBtn.addEventListener("click", async () => {
    if (!selectedFile && !selectedSampleKey) {
      window.showToast("Please upload a CSV/JSON file or load a sample dataset.");
      return;
    }

    const formData = new FormData();
    if (selectedFile) formData.append("file", selectedFile);
    if (selectedSampleKey) formData.append("sample_key", selectedSampleKey);
    formData.append("prediction_type", predType.value);
    formData.append("goal_text", goalText.value.trim());
    formData.append("target_col", targetColInput.value.trim());

    analyzeBtn.disabled = true;
    analyzeBtn.textContent = "Training & Evaluating Models...";
    setStepPill(2);

    try {
      const res = await fetch("/api/predictive/analyze", { method: "POST", body: formData });
      const data = await res.json();
      if (!res.ok) {
        window.showToast(data.error || "Analysis failed.");
        return;
      }

      if (!data.suitable) {
        emptyResults.style.display = "block";
        resultsPanel.style.display = "none";
        emptyResults.innerHTML = `
          <div class="empty-state">
            <div class="empty-state-title">Insufficient Data for Reliable Prediction</div>
            <p class="empty-state-desc">${data.error}</p>
          </div>`;
        return;
      }

      renderResults(data);
      setStepPill(3);
      loadHistory();
    } catch (_) {
      window.showToast("Error connecting to ML backend.");
    } finally {
      analyzeBtn.disabled = false;
      analyzeBtn.textContent = "Analyze My Data \u2192";
    }
  });

  function renderResults(data) {
    lastRunState = data;
    emptyResults.style.display = "none";
    resultsPanel.style.display = "flex";

    taskBadge.textContent = `${data.task_type.toUpperCase()} · ${data.best_model}`;
    profileLine.textContent = `Dataset: ${data.dataset_name} (${data.profile.rows} rows, ${data.profile.cols} columns, target: "${data.target_column}")`;

    const m = data.best_metrics;
    if (data.task_type === "classification") {
      metricsGrid.innerHTML = `
        <div class="metric-box"><div class="metric-label">Accuracy</div><div class="metric-val">${(m.accuracy * 100).toFixed(1)}%</div></div>
        <div class="metric-box"><div class="metric-label">Precision</div><div class="metric-val">${(m.precision * 100).toFixed(1)}%</div></div>
        <div class="metric-box"><div class="metric-label">Recall</div><div class="metric-val">${(m.recall * 100).toFixed(1)}%</div></div>
        <div class="metric-box"><div class="metric-label">F1 Score</div><div class="metric-val">${(m.f1_score * 100).toFixed(1)}%</div></div>`;
    } else {
      metricsGrid.innerHTML = `
        <div class="metric-box"><div class="metric-label">R² Score</div><div class="metric-val">${m.r2_score}</div></div>
        <div class="metric-box"><div class="metric-label">RMSE</div><div class="metric-val">${m.rmse}</div></div>
        <div class="metric-box"><div class="metric-label">MAE</div><div class="metric-val">${m.mae}</div></div>
        <div class="metric-box"><div class="metric-label">MSE</div><div class="metric-val">${m.mse}</div></div>`;
    }

    const metricCol = data.task_type === "classification" ? "F1 Score" : "R² Score";
    comparisonTable.innerHTML = `
      <thead><tr><th>Model</th><th>${metricCol}</th><th>Details</th></tr></thead>
      <tbody>
        ${data.model_comparison
          .map((row) => {
            const detail =
              data.task_type === "classification"
                ? `Acc: ${(row.metrics.accuracy * 100).toFixed(1)}%`
                : `RMSE: ${row.metrics.rmse} · MAE: ${row.metrics.mae}`;
            return `<tr><td><strong>${row.model}</strong></td><td>${row.score}</td><td>${detail}</td></tr>`;
          })
          .join("")}
      </tbody>`;

    explanationBox.textContent = data.explanation;

    // Render What-If inputs
    whatifResult.style.display = "none";
    whatifInputs.innerHTML = data.feature_schema
      .map((f) => {
        if (f.dtype === "numeric") {
          return `
            <div>
              <label style="display:block;font-size:12px;font-weight:600;margin-bottom:4px;">${f.name} (baseline: ${f.default})</label>
              <input type="number" step="any" class="input-field whatif-field" data-name="${f.name}" data-default="${f.default}" value="${f.default}" />
            </div>`;
        }
        return `
          <div>
            <label style="display:block;font-size:12px;font-weight:600;margin-bottom:4px;">${f.name} (baseline: ${f.default})</label>
            <select class="input-field whatif-field" data-name="${f.name}" data-default="${f.default}">
              ${(f.options || []).map((opt) => `<option value="${opt}" ${opt === f.default ? "selected" : ""}>${opt}</option>`).join("")}
            </select>
          </div>`;
      })
      .join("");
  }

  whatifBtn.addEventListener("click", async () => {
    if (!lastRunState) return;
    const baseline = {};
    const scenario = {};
    document.querySelectorAll(".whatif-field").forEach((el) => {
      baseline[el.dataset.name] = el.dataset.default;
      scenario[el.dataset.name] = el.value;
    });

    const res = await fetch("/api/predictive/what-if", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        sample_key: lastRunState.sample_key || "",
        dataset_token: lastRunState.dataset_token || "",
        target_col: lastRunState.target_column,
        task_type: lastRunState.task_type,
        best_model: lastRunState.best_model,
        baseline_inputs: baseline,
        scenario_inputs: scenario,
      }),
    });
    const out = await res.json();
    if (!res.ok) {
      window.showToast(out.error || "What-If failed.");
      return;
    }

    whatifResult.style.display = "block";
    if (out.task_type === "regression") {
      const sign = out.delta >= 0 ? "+" : "";
      whatifResult.innerHTML = `
        <strong>Baseline Prediction:</strong> ${out.baseline_prediction} &nbsp;|&nbsp;
        <strong>Scenario Prediction:</strong> ${out.scenario_prediction} &nbsp;|&nbsp;
        <strong>Change:</strong> <span style="color:var(--brand-primary);font-weight:700;">${sign}${out.delta}</span>`;
    } else {
      whatifResult.innerHTML = `
        <strong>Baseline Class:</strong> ${out.baseline_prediction} &nbsp;|&nbsp;
        <strong>Scenario Class:</strong> ${out.scenario_prediction}`;
    }
  });

  async function loadHistory() {
    const res = await fetch("/api/predictive/history");
    if (!res.ok) return;
    const data = await res.json();
    if (!data.history.length) {
      historyList.textContent = "No ML runs yet.";
      return;
    }
    historyList.innerHTML = data.history
      .map(
        (h) => `
        <div style="padding:8px 0;border-bottom:1px solid var(--border-subtle);">
          <div style="font-weight:600;color:var(--text-primary);">${h.dataset_name}</div>
          <div style="font-size:12px;">${h.best_model} · Target: ${h.target_column} (${h.row_count} rows)</div>
        </div>`
      )
      .join("");
  }

  loadHistory();
})();
