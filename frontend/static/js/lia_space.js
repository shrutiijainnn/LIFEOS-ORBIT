/* ==========================================================================
   LIFEOS ORBIT — LIA SPACE CLIENT INTERACTION
   ========================================================================== */

(function () {
  const chatList = document.getElementById("lia-chat-list");
  const chatSearch = document.getElementById("lia-chat-search");
  const newChatBtn = document.getElementById("lia-new-chat-btn");
  const quickNewBtn = document.getElementById("lia-quick-new-btn");
  const welcomeEl = document.getElementById("lia-welcome");
  const messagesEl = document.getElementById("lia-messages");
  const thinkingEl = document.getElementById("lia-thinking");
  const thinkingSub = document.getElementById("lia-thinking-sub");
  const inputEl = document.getElementById("lia-input");

  const attachInput = document.getElementById("lia-attach-input");
  const attachBtn = document.getElementById("lia-attach-btn");
  const webBtn = document.getElementById("lia-web-btn");
  const docSelect = document.getElementById("lia-doc-select");
  const toolSelect = document.getElementById("lia-tool-select");
  const sendBtn = document.getElementById("lia-send-btn");

  const ROBOT_SRC = "/static/images/lia-robot.jpg";
  const USER_INITIAL =
    (document.querySelector(".profile-avatar") &&
      document.querySelector(".profile-avatar").textContent.trim()) ||
    "U";

  let activeChatId = null;
  let attachedFile = null;
  let webMode = false;

  function escapeHtml(str) {
    return (str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");
  }

  function groupLabel(isoStr) {
    if (!isoStr) return "Today";
    const dt = new Date(isoStr.replace(" ", "T") + "Z");
    const diffDays = Math.floor((Date.now() - dt.getTime()) / (1000 * 60 * 60 * 24));
    if (diffDays <= 0) return "Today";
    if (diffDays === 1) return "Yesterday";
    return "This Week";
  }

  async function loadChats() {
    const q = chatSearch.value.trim();
    const res = await fetch(`/api/lia/chats?q=${encodeURIComponent(q)}`);
    if (!res.ok) return;
    const data = await res.json();

    if (!data.chats.length) {
      chatList.innerHTML =
        '<div style="font-size:12.5px;color:var(--text-muted);padding:12px 6px;">No chats yet. Start a conversation!</div>';
    } else {
      const groups = { Today: [], Yesterday: [], "This Week": [] };
      data.chats.forEach((c) => {
        const g = groupLabel(c.updated_at || c.created_at);
        groups[g].push(c);
      });

      let html = "";
      ["Today", "Yesterday", "This Week"].forEach((gName) => {
        if (!groups[gName].length) return;
        html += `<div class="lia-group-label">${gName}</div>`;
        html += groups[gName]
          .map(
            (c) => `
            <div class="lia-chat-item ${c.id === activeChatId ? "active" : ""}" data-chat-id="${c.id}">
              <div style="display:flex;align-items:center;gap:9px;min-width:0;">
                <span style="opacity:0.7;">💬</span>
                <div style="min-width:0;">
                  <div style="font-size:13px;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${escapeHtml(c.title)}</div>
                  <div class="lia-chat-meta">${gName}</div>
                </div>
              </div>
              <button type="button" class="btn btn-ghost btn-sm" data-del-chat="${c.id}" style="padding:4px 6px;color:var(--text-muted);" title="Delete chat" aria-label="Delete chat">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/><path d="M10 11v6M14 11v6"/>
                </svg>
              </button>
            </div>`
          )
          .join("");
      });
      chatList.innerHTML = html;
    }

    if (docSelect.options.length <= 1 && data.documents) {
      data.documents.forEach((d) => {
        const opt = document.createElement("option");
        opt.value = d.id;
        opt.textContent = `📄 ${d.filename}`;
        docSelect.appendChild(opt);
      });
    }
  }

  function renderMessageRow(sender, content) {
    if (sender === "user") {
      return `
        <div class="lia-msg-row user">
          <div class="lia-bubble user">${escapeHtml(content)}</div>
          <div class="profile-avatar" style="width:30px;height:30px;font-size:12px;flex-shrink:0;">${USER_INITIAL}</div>
        </div>`;
    }
    return `
      <div class="lia-msg-row lia">
        <img src="${ROBOT_SRC}" alt="LIA" class="lia-mini-bot-avatar" />
        <div class="lia-bubble lia">${escapeHtml(content)}</div>
      </div>`;
  }

  async function openChat(id) {
    activeChatId = id;
    const res = await fetch(`/api/lia/chats/${id}/messages`);
    if (!res.ok) return;
    const data = await res.json();
    welcomeEl.style.display = "none";
    messagesEl.style.display = "flex";
    messagesEl.innerHTML = data.messages.map((m) => renderMessageRow(m.sender, m.content)).join("");
    messagesEl.scrollTop = messagesEl.scrollHeight;
    loadChats();
  }

  function resetToNewChat() {
    activeChatId = null;
    messagesEl.style.display = "none";
    messagesEl.innerHTML = "";
    welcomeEl.style.display = "block";
    loadChats();
  }

  newChatBtn.addEventListener("click", resetToNewChat);
  quickNewBtn.addEventListener("click", resetToNewChat);

  attachBtn.addEventListener("click", () => attachInput.click());
  attachInput.addEventListener("change", () => {
    if (attachInput.files.length) {
      attachedFile = attachInput.files[0];
      attachBtn.classList.add("active");
      attachBtn.textContent = `📎 ${attachedFile.name.slice(0, 12)}`;
    }
  });

  webBtn.addEventListener("click", () => {
    webMode = !webMode;
    webBtn.classList.toggle("active", webMode);
    window.showToast(webMode ? "Web Search framing enabled" : "Web Search framing off");
  });

  chatList.addEventListener("click", async (e) => {
    const del = e.target.closest("[data-del-chat]");
    if (del) {
      e.stopPropagation();
      const id = Number(del.dataset.delChat);
      await fetch(`/api/lia/chats/${id}`, { method: "DELETE" });
      if (activeChatId === id) resetToNewChat();
      else loadChats();
      return;
    }
    const item = e.target.closest("[data-chat-id]");
    if (item) openChat(Number(item.dataset.chatId));
  });

  document.querySelectorAll(".lia-cap-card").forEach((card) => {
    card.addEventListener("click", () => {
      inputEl.value = card.dataset.prompt;
      sendMessage();
    });
  });

  async function sendMessage() {
    const text = inputEl.value.trim();
    if (!text && !attachedFile) return;

    welcomeEl.style.display = "none";
    messagesEl.style.display = "flex";
    const previewUser = attachedFile ? `${text || "Analyze attached file"}\n[Attached: ${attachedFile.name}]` : text;
    messagesEl.innerHTML += renderMessageRow("user", previewUser);
    messagesEl.scrollTop = messagesEl.scrollHeight;

    inputEl.value = "";
    thinkingSub.textContent = attachedFile
      ? `Analyzing ${attachedFile.name}`
      : toolSelect.value
      ? `Running ${toolSelect.value}`
      : "Analyzing your request";
    thinkingEl.style.display = "flex";
    sendBtn.disabled = true;

    try {
      const formData = new FormData();
      if (activeChatId) formData.append("chat_id", String(activeChatId));
      formData.append("message", webMode ? `[Web Research Context] ${text}` : text);
      if (docSelect.value) formData.append("doc_id", docSelect.value);
      if (toolSelect.value) formData.append("tool_mode", toolSelect.value);
      if (attachedFile) formData.append("attachment", attachedFile);

      const res = await fetch("/api/lia/send", { method: "POST", body: formData });
      const data = await res.json();
      if (res.ok) {
        activeChatId = data.chat_id;
        messagesEl.innerHTML += renderMessageRow("lia", data.reply);
        messagesEl.scrollTop = messagesEl.scrollHeight;
        attachedFile = null;
        attachInput.value = "";
        attachBtn.classList.remove("active");
        attachBtn.textContent = "📎 Attach";
        loadChats();
      } else {
        window.showToast(data.error || "Unable to send message.");
      }
    } finally {
      thinkingEl.style.display = "none";
      sendBtn.disabled = false;
    }
  }

  sendBtn.addEventListener("click", sendMessage);
  inputEl.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  });
  chatSearch.addEventListener("input", loadChats);
  loadChats();
})();
