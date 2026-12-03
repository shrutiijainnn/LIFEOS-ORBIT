/* ==========================================================================
   LIFEOS ORBIT — DOCUMENT INTELLIGENCE CLIENT LOGIC
   ========================================================================== */

(function () {
  const uploadZone = document.getElementById("doc-upload-zone");
  const uploadBtn = document.getElementById("doc-upload-btn");
  const fileInput = document.getElementById("doc-file-input");

  const searchInput = document.getElementById("doc-search-input");
  const typeFilter = document.getElementById("doc-type-filter");
  const viewGridBtn = document.getElementById("view-grid-btn");
  const viewListBtn = document.getElementById("view-list-btn");
  const listContainer = document.getElementById("doc-list-container");

  const emptyState = document.getElementById("doc-empty-state");
  const activeWorkspace = document.getElementById("doc-active-workspace");
  const activeTitle = document.getElementById("active-doc-title");
  const activeMeta = document.getElementById("active-doc-meta");
  const outputTitle = document.getElementById("doc-output-title");
  const outputBox = document.getElementById("doc-output-box");
  const copyOutputBtn = document.getElementById("copy-output-btn");

  const askControls = document.getElementById("ask-controls");
  const askInput = document.getElementById("ask-question-input");
  const askSubmitBtn = document.getElementById("ask-submit-btn");

  const translateControls = document.getElementById("translate-controls");
  const translateLang = document.getElementById("translate-lang-select");
  const translateSubmitBtn = document.getElementById("translate-submit-btn");

  const toolCards = document.querySelectorAll(".doc-tool-card");
  const tabBtns = document.querySelectorAll(".doc-tab-btn");

  let documents = [];
  let selectedDoc = null;
  let currentTab = "preview";

  function badgeClass(ext) {
    if (ext === "pdf") return "file-type-pdf";
    if (ext === "docx") return "file-type-docx";
    if (ext === "pptx") return "file-type-pptx";
    if (ext === "csv") return "file-type-csv";
    if (ext === "jpg" || ext === "jpeg" || ext === "png") return "file-type-img";
    return "file-type-txt";
  }

  async function fetchDocuments() {
    const q = searchInput.value.trim();
    const type = typeFilter.value;
    const res = await fetch(`/api/documents?q=${encodeURIComponent(q)}&type=${encodeURIComponent(type)}`);
    if (!res.ok) return;
    const data = await res.json();
    documents = data.documents || [];
    renderList();
  }

  function renderList() {
    if (!documents.length) {
      listContainer.innerHTML = `
        <div class="empty-state" style="margin:auto 0;">
          <div class="empty-state-title">No documents yet</div>
          <p class="empty-state-desc">Upload a PDF, DOCX, PPTX, TXT, CSV, or image above to get started.</p>
        </div>`;
      return;
    }

    listContainer.innerHTML = documents
      .map((doc) => {
        const isSelected = selectedDoc && selectedDoc.id === doc.id;
        return `
          <div class="doc-item-row ${isSelected ? "selected" : ""}" data-id="${doc.id}">
            <div class="doc-item-left">
              <div class="file-type-badge ${badgeClass(doc.file_type)}">${doc.file_type}</div>
              <div style="min-width:0;">
                <div class="doc-item-name" title="${doc.filename}">${doc.filename}</div>
                <div class="doc-item-meta">${doc.file_type.toUpperCase()} · ${doc.file_size_label}</div>
              </div>
            </div>
            <button type="button" class="doc-delete-btn" data-delete-id="${doc.id}" title="Delete document" aria-label="Delete document">
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/><path d="M10 11v6M14 11v6"/>
              </svg>
            </button>
          </div>`;
      })
      .join("");
  }

  async function selectDocument(docId) {
    const res = await fetch(`/api/documents/${docId}`);
    if (!res.ok) return;
    const data = await res.json();
    selectedDoc = data.document;
    renderList();

    emptyState.style.display = "none";
    activeWorkspace.style.display = "flex";
    activeTitle.textContent = selectedDoc.filename;
    activeMeta.textContent = `${selectedDoc.file_type.toUpperCase()} · ${selectedDoc.file_size_label} · ${selectedDoc.word_count} words`;

    setTab(currentTab);
  }

  async function runTool(action, extra = {}) {
    if (!selectedDoc) {
      window.showToast("Please upload or select a document first.");
      return;
    }
    outputTitle.textContent = "Processing...";
    outputBox.textContent = "Analyzing document...";

    const res = await fetch(`/api/documents/${selectedDoc.id}/process`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action, ...extra }),
    });
    const data = await res.json();
    if (!res.ok) {
      outputTitle.textContent = "Error";
      outputBox.textContent = data.error || "Unable to process document.";
      return;
    }
    outputTitle.textContent = data.result.title;
    outputBox.textContent = data.result.content;
  }

  function setTab(tab) {
    currentTab = tab;
    tabBtns.forEach((b) => b.classList.toggle("active", b.dataset.tab === tab));
    toolCards.forEach((c) => c.classList.toggle("active", c.dataset.tool === tab));

    askControls.style.display = tab === "ask" ? "flex" : "none";
    translateControls.style.display = tab === "translate" ? "flex" : "none";

    if (!selectedDoc) return;

    if (tab === "preview") {
      outputTitle.textContent = "Extracted Document Text";
      outputBox.textContent = selectedDoc.extracted_text || "No readable text extracted.";
    } else if (tab === "summary" || tab === "extract" || tab === "notes") {
      runTool(tab);
    } else if (tab === "ask") {
      outputTitle.textContent = "Ask Document";
      outputBox.textContent = "Type a question above and click Ask to query this document.";
    } else if (tab === "translate") {
      outputTitle.textContent = "Translate Document";
      outputBox.textContent = "Choose a target language above and click Translate.";
    }
  }

  async function uploadFiles(fileList) {
    if (!fileList || !fileList.length) return;
    const formData = new FormData();
    for (const f of fileList) {
      formData.append("files", f);
    }

    uploadBtn.disabled = true;
    uploadBtn.textContent = "Uploading...";

    try {
      const res = await fetch("/api/documents/upload", {
        method: "POST",
        body: formData,
      });
      const data = await res.json();
      if (!res.ok) {
        window.showToast(data.error || "Upload failed.");
      } else {
        window.showToast(`Uploaded ${data.uploaded.length} document(s)`);
        await fetchDocuments();
        if (data.uploaded.length) {
          await selectDocument(data.uploaded[0].id);
        }
      }
    } catch (_) {
      window.showToast("Upload failed. Please try again.");
    } finally {
      uploadBtn.disabled = false;
      uploadBtn.textContent = "+ Upload Files";
      fileInput.value = "";
    }
  }

  // Events
  uploadBtn.addEventListener("click", () => fileInput.click());
  fileInput.addEventListener("change", () => uploadFiles(fileInput.files));

  uploadZone.addEventListener("dragover", (e) => {
    e.preventDefault();
    uploadZone.classList.add("drag-over");
  });
  uploadZone.addEventListener("dragleave", () => uploadZone.classList.remove("drag-over"));
  uploadZone.addEventListener("drop", (e) => {
    e.preventDefault();
    uploadZone.classList.remove("drag-over");
    uploadFiles(e.dataTransfer.files);
  });

  listContainer.addEventListener("click", async (e) => {
    const delBtn = e.target.closest("[data-delete-id]");
    if (delBtn) {
      e.stopPropagation();
      const id = Number(delBtn.dataset.deleteId);
      const res = await fetch(`/api/documents/${id}`, { method: "DELETE" });
      if (res.ok) {
        window.showToast("Document deleted");
        if (selectedDoc && selectedDoc.id === id) {
          selectedDoc = null;
          activeWorkspace.style.display = "none";
          emptyState.style.display = "flex";
        }
        fetchDocuments();
      }
      return;
    }

    const row = e.target.closest(".doc-item-row");
    if (row) {
      selectDocument(Number(row.dataset.id));
    }
  });

  searchInput.addEventListener("input", fetchDocuments);
  typeFilter.addEventListener("change", fetchDocuments);

  viewGridBtn.addEventListener("click", () => {
    listContainer.classList.add("grid-view");
    viewGridBtn.classList.add("active");
    viewListBtn.classList.remove("active");
  });
  viewListBtn.addEventListener("click", () => {
    listContainer.classList.remove("grid-view");
    viewListBtn.classList.add("active");
    viewGridBtn.classList.remove("active");
  });

  toolCards.forEach((card) => {
    card.addEventListener("click", () => {
      if (!selectedDoc) {
        window.showToast("Select or upload a document first.");
        return;
      }
      setTab(card.dataset.tool);
    });
  });

  tabBtns.forEach((btn) => {
    btn.addEventListener("click", () => setTab(btn.dataset.tab));
  });

  askSubmitBtn.addEventListener("click", () => {
    runTool("ask", { question: askInput.value });
  });
  askInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      runTool("ask", { question: askInput.value });
    }
  });

  translateSubmitBtn.addEventListener("click", () => {
    runTool("translate", { target_lang: translateLang.value });
  });

  copyOutputBtn.addEventListener("click", async () => {
    if (!outputBox.textContent) return;
    await navigator.clipboard.writeText(outputBox.textContent);
    window.showToast("Copied output to clipboard");
  });

  fetchDocuments();
})();
