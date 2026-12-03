/* ==========================================================================
   LIFEOS ORBIT — AI CREATE INTERACTIVE WORKFLOW
   ========================================================================== */

(function () {
  const promptEl = document.getElementById("ac-prompt");
  const styleSelect = document.getElementById("ac-style-select");
  const ratioSelect = document.getElementById("ac-ratio-select");
  const generateBtn = document.getElementById("ac-generate-btn");
  const selectedBadge = document.getElementById("ac-selected-badge");

  const refInput = document.getElementById("ac-ref-input");
  const addImgBtn = document.getElementById("ac-add-img-btn");

  const resultCard = document.getElementById("ac-result-card");
  const statusTitle = document.getElementById("ac-status-title");
  const statusSub = document.getElementById("ac-status-sub");
  const previewFrame = document.getElementById("ac-preview-frame");
  const downloadBtn = document.getElementById("ac-download-btn");
  const copyBtn = document.getElementById("ac-copy-btn");
  const favBtn = document.getElementById("ac-fav-btn");
  const enhanceBtn = document.getElementById("ac-enhance-btn");

  const galleryGrid = document.getElementById("ac-gallery-grid");
  const viewCreate = document.getElementById("ac-view-create");
  const recentSection = document.getElementById("ac-recent-section");
  const viewInspire = document.getElementById("ac-view-inspiration");

  let outputType = "image";
  let category = "Generate Image";
  let activeFilter = "all";
  let currentCreation = null;
  let refFile = null;

  function setActiveTool(type, cat) {
    outputType = type;
    category = cat;
    selectedBadge.textContent = cat;
    document.querySelectorAll(".ac-tool-card").forEach((c) => {
      c.classList.toggle("active", c.dataset.cat === cat);
    });
  }

  document.querySelectorAll(".ac-tool-card").forEach((card) => {
    card.addEventListener("click", () => {
      if (card.id === "ac-more-tools-btn") {
        document.querySelector('[data-tab="templates"]').click();
        return;
      }
      setActiveTool(card.dataset.type, card.dataset.cat);
    });
  });

  // Top Tabs
  document.querySelectorAll(".ac-tab-btn").forEach((tab) => {
    tab.addEventListener("click", () => {
      document.querySelectorAll(".ac-tab-btn").forEach((t) => t.classList.remove("active"));
      tab.classList.add("active");
      const name = tab.dataset.tab;
      viewCreate.style.display = name === "create" || name === "templates" ? "block" : "none";
      recentSection.style.display = name === "create" || name === "my-creations" ? "block" : "none";
      viewInspire.style.display = name === "inspiration" ? "block" : "none";
    });
  });

  document.getElementById("ac-view-tpls-btn").addEventListener("click", () => {
    window.showToast("Select any Quick Template card to pre-fill your prompt!");
  });

  // Quick Templates
  document.querySelectorAll(".ac-tpl-tile").forEach((tile) => {
    tile.addEventListener("click", () => {
      setActiveTool(tile.dataset.tplType, tile.dataset.tplCat);
      styleSelect.value = tile.dataset.tplStyle;
      promptEl.value = tile.dataset.tplPrompt;
      promptEl.focus();
      window.showToast(`Loaded template: ${tile.querySelector(".ac-tpl-label").textContent}`);
    });
  });

  // Inspiration
  document.querySelectorAll("[data-inspire]").forEach((card) => {
    card.addEventListener("click", () => {
      const t = card.dataset.inspireType;
      setActiveTool(t, t === "image" ? "Generate Image" : t === "graphic" ? "Design / Graphics" : "Write Content");
      promptEl.value = card.dataset.inspire;
      document.querySelector('[data-tab="create"]').click();
    });
  });

  addImgBtn.addEventListener("click", () => refInput.click());
  refInput.addEventListener("change", () => {
    if (refInput.files.length) {
      refFile = refInput.files[0];
      addImgBtn.textContent = `Attached: ${refFile.name.slice(0, 14)}`;
    }
  });

  function setStepProgress(stepNum) {
    for (let i = 1; i <= 4; i++) {
      const el = document.getElementById(`step-${i}`);
      if (el) el.classList.toggle("done", i <= stepNum);
    }
  }

  function renderCreationResult(item) {
    currentCreation = item;
    resultCard.style.display = "block";
    setStepProgress(4);
    statusTitle.textContent = `${item.category} Ready`;
    statusSub.textContent = `${item.style} · ${item.aspect_ratio} · Saved to My Creations`;

    favBtn.textContent = item.is_favorite ? "★ Favorited" : "☆ Favorite";

    if (item.file_url) {
      previewFrame.innerHTML = `<img src="${item.file_url}?t=${Date.now()}" alt="${item.title}" />`;
      downloadBtn.style.display = "inline-flex";
      downloadBtn.href = item.download_url;
      copyBtn.style.display = "none";
    } else {
      previewFrame.innerHTML = `<div class="ac-text-preview">${item.output_content.replace(/</g, "&lt;")}</div>`;
      downloadBtn.style.display = item.download_url ? "inline-flex" : "none";
      downloadBtn.href = item.download_url || "#";
      copyBtn.style.display = "inline-flex";
    }
  }

  async function runGeneration(customPrompt = null) {
    const prompt = (customPrompt ?? promptEl.value).trim();
    if (!prompt) {
      window.showToast("Please describe what you want to create.");
      return;
    }

    resultCard.style.display = "block";
    statusTitle.textContent = `Generating your ${outputType}...`;
    statusSub.textContent = "LIA is creating it for you. This may take a few seconds...";
    previewFrame.innerHTML = '<div style="padding:36px;color:var(--text-muted);font-size:13.5px;">Crafting your creation...</div>';
    setStepProgress(1);
    const t2 = setTimeout(() => setStepProgress(2), 500);
    const t3 = setTimeout(() => setStepProgress(3), 1200);

    generateBtn.disabled = true;
    generateBtn.textContent = "Generating...";

    try {
      const formData = new FormData();
      formData.append("prompt", prompt);
      formData.append("category", category);
      formData.append("output_type", outputType);
      formData.append("style", styleSelect.value);
      formData.append("aspect_ratio", ratioSelect.value);
      if (refFile) formData.append("reference_image", refFile);

      const res = await fetch("/api/create/generate", { method: "POST", body: formData });
      const data = await res.json();
      clearTimeout(t2);
      clearTimeout(t3);

      if (!res.ok) {
        statusTitle.textContent = "Generation Failed";
        statusSub.textContent = data.error || "Unable to create.";
        return;
      }

      renderCreationResult(data.creation);
      loadGallery();
    } catch (_) {
      statusTitle.textContent = "Connection Error";
      statusSub.textContent = "Please check server and retry.";
    } finally {
      generateBtn.disabled = false;
      generateBtn.textContent = "Generate";
    }
  }

  generateBtn.addEventListener("click", () => runGeneration());

  enhanceBtn.addEventListener("click", () => {
    if (!currentCreation) return;
    const enhanced = `${currentCreation.prompt} — enhanced with richer lighting, sharper composition, and refined details`;
    promptEl.value = enhanced;
    runGeneration(enhanced);
  });

  favBtn.addEventListener("click", async () => {
    if (!currentCreation) return;
    const res = await fetch(`/api/create/${currentCreation.id}/favorite`, { method: "POST" });
    if (res.ok) {
      const d = await res.json();
      currentCreation.is_favorite = d.is_favorite;
      favBtn.textContent = d.is_favorite ? "★ Favorited" : "☆ Favorite";
      loadGallery();
    }
  });

  copyBtn.addEventListener("click", async () => {
    if (!currentCreation) return;
    await navigator.clipboard.writeText(currentCreation.output_content);
    window.showToast("Copied output to clipboard");
  });

  document.querySelectorAll(".ac-filter-pill").forEach((pill) => {
    pill.addEventListener("click", () => {
      document.querySelectorAll(".ac-filter-pill").forEach((p) => p.classList.remove("active"));
      pill.classList.add("active");
      activeFilter = pill.dataset.filter;
      loadGallery();
    });
  });

  async function loadGallery() {
    const res = await fetch(`/api/create/list?filter=${encodeURIComponent(activeFilter)}`);
    if (!res.ok) return;
    const data = await res.json();
    const items = data.creations || [];
    if (!items.length) {
      galleryGrid.innerHTML =
        '<div class="empty-state" style="grid-column:1/-1;"><div class="empty-state-title">No creations yet</div><p class="empty-state-desc">Pick a template or describe an idea above and click Generate.</p></div>';
      return;
    }

    galleryGrid.innerHTML = items
      .map((item) => {
        const thumb = item.file_url
          ? `<img src="${item.file_url}" alt="${item.title}" loading="lazy" />`
          : `<div style="padding:10px;font-size:11.5px;color:var(--text-secondary);text-align:center;">${item.category}</div>`;
        return `
          <div class="ac-gallery-card" data-open-id="${item.id}">
            <div class="ac-gallery-thumb">${thumb}</div>
            <div style="padding:9px 10px;">
              <div style="font-size:12.5px;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${item.title}</div>
              <div style="font-size:11px;color:var(--text-muted);display:flex;justify-content:space-between;margin-top:2px;">
                <span>${item.category}</span>
                <span>${item.is_favorite ? "★" : ""}</span>
              </div>
            </div>
          </div>`;
      })
      .join("");

    galleryGrid.querySelectorAll("[data-open-id]").forEach((card) => {
      card.addEventListener("click", () => {
        const item = items.find((x) => x.id === Number(card.dataset.openId));
        if (item) {
          renderCreationResult(item);
          resultCard.scrollIntoView({ behavior: "smooth", block: "nearest" });
        }
      });
    });
  }

  loadGallery();
})();
