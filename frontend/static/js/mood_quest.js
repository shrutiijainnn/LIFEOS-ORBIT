/* ==========================================================================
   LIFEOS ORBIT — MOOD QUEST INTERACTIVE GAMES, TREND CHART & CHECK-IN
   ========================================================================== */

(function () {
  const moodBtns = document.querySelectorAll(".mq-mood-btn[data-mood]");
  const customInput = document.getElementById("mq-custom-input");
  const customFocusBtn = document.getElementById("mq-custom-focus-btn");
  const checkinBtn = document.getElementById("mq-checkin-btn");
  const suggestionBox = document.getElementById("mq-suggestion-box");
  const suggestionMsg = document.getElementById("mq-suggestion-msg");
  const recommendedChips = document.getElementById("mq-recommended-chips");

  const seeMoreBtn = document.getElementById("mq-see-more-btn");
  const modalBackdrop = document.getElementById("mq-modal-backdrop");
  const modalTitle = document.getElementById("mq-modal-title");
  const modalBody = document.getElementById("mq-modal-body");
  const modalClose = document.getElementById("mq-modal-close");

  const quotes = [
    "💡 A small break can bring a big change. Your mood matters! 💜",
    "🌱 Progress isn't always loud — resting is part of growing.",
    "✨ One calm breath can reset your next hour of focus.",
    "🎯 You don't have to finish everything today — just the next small step.",
    "🌈 Be kind to your mind; it works hard for you every day.",
  ];
  let quoteIdx = 0;

  let selectedMood = "";
  let showingMore = false;
  let activeInterval = null;
  let activeRaf = null;

  const emojiMap = {
    Happy: "😊",
    Calm: "😌",
    Tired: "😴",
    Sad: "😔",
    Stressed: "😣",
    Anxious: "😟",
    Neutral: "😐",
  };

  function updateQuote() {
    document.getElementById("mq-quote-text").textContent = quotes[quoteIdx];
    document.getElementById("mq-quote-idx").textContent = `${quoteIdx + 1}/${quotes.length}`;
  }
  document.getElementById("mq-quote-prev").addEventListener("click", () => {
    quoteIdx = (quoteIdx - 1 + quotes.length) % quotes.length;
    updateQuote();
  });
  document.getElementById("mq-quote-next").addEventListener("click", () => {
    quoteIdx = (quoteIdx + 1) % quotes.length;
    updateQuote();
  });

  customFocusBtn.addEventListener("click", () => {
    selectedMood = "";
    moodBtns.forEach((b) => b.classList.remove("active"));
    customFocusBtn.classList.add("active");
    customInput.focus();
  });

  seeMoreBtn.addEventListener("click", () => {
    showingMore = !showingMore;
    document.querySelectorAll(".extra-game").forEach((el) => {
      el.style.display = showingMore ? "block" : "none";
    });
    seeMoreBtn.textContent = showingMore ? "Show Fewer" : "See More Games \u2192";
  });

  moodBtns.forEach((btn) => {
    if (btn.id === "mq-custom-focus-btn") return;
    btn.addEventListener("click", () => {
      moodBtns.forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      selectedMood = btn.dataset.mood;
    });
  });

  checkinBtn.addEventListener("click", async () => {
    const note = customInput.value.trim();
    if (!selectedMood && !note) {
      window.showToast("Please select a mood or describe how you feel.");
      return;
    }
    const res = await fetch("/api/mood/checkin", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ mood: selectedMood, custom_note: note }),
    });
    const data = await res.json();
    if (!res.ok) {
      window.showToast(data.error || "Check-in failed.");
      return;
    }
    suggestionBox.style.display = "block";
    suggestionMsg.innerHTML = `<strong>${data.mood}:</strong> ${data.message}`;
    recommendedChips.innerHTML = data.recommended_games
      .map((g) => `<button type="button" class="btn btn-primary btn-sm" data-launch-game="${g}">Play ${g}</button>`)
      .join("");
    customInput.value = "";
    loadOverview();
  });

  recommendedChips.addEventListener("click", (e) => {
    const btn = e.target.closest("[data-launch-game]");
    if (btn) openActivity(btn.dataset.launchGame);
  });

  document.querySelectorAll("[data-game]").forEach((el) => {
    el.addEventListener("click", () => openActivity(el.dataset.game));
  });

  document.getElementById("mq-refresh-sug-btn").addEventListener("click", () => {
    window.showToast("Try Color Connect, Word Quest, Number Puzzle, or Zen Garden!");
  });

  function clearLoops() {
    if (activeInterval) {
      clearInterval(activeInterval);
      activeInterval = null;
    }
    if (activeRaf) {
      cancelAnimationFrame(activeRaf);
      activeRaf = null;
    }
  }

  function closeModal() {
    clearLoops();
    modalBackdrop.classList.remove("open");
  }
  modalClose.addEventListener("click", closeModal);
  modalBackdrop.addEventListener("click", (e) => {
    if (e.target === modalBackdrop) closeModal();
  });

  function openActivity(name) {
    clearLoops();
    modalTitle.textContent = name;
    modalBackdrop.classList.add("open");

    // 1. BREATHE & GLOW (4-4-4-4 Box Breathing with animated Lotus SVG)
    if (name === "Breathe & Glow") {
      const steps = [
        { label: "Inhale Slowly", scale: 1.25 },
        { label: "Hold Gently", scale: 1.25 },
        { label: "Exhale Slowly", scale: 0.88 },
        { label: "Rest", scale: 0.88 },
      ];
      let stepIdx = 0;
      let secLeft = 4;
      let cycles = 0;
      modalBody.innerHTML = `
        <div class="mq-game-hud"><span>4-4-4-4 Box Breathing</span><span>Cycles: <strong id="bg-cycles">0</strong></span></div>
        <div style="text-align:center;padding:18px 0;">
          <div id="breath-orb" style="width:132px;height:132px;margin:0 auto 18px;border-radius:50%;background:radial-gradient(circle,#34d399,#6366f1);display:grid;place-items:center;color:#fff;box-shadow:0 0 36px rgba(52,211,153,0.45);transition:transform 3.6s ease-in-out;transform:scale(1.25);">
            <div><div style="font-size:28px;">🪷</div><div id="bg-sec" style="font-size:20px;font-weight:800;">4s</div></div>
          </div>
          <div id="breath-phase" style="font-size:18px;font-weight:700;">${steps[0].label}</div>
        </div>`;
      activeInterval = setInterval(() => {
        secLeft -= 1;
        if (secLeft <= 0) {
          stepIdx = (stepIdx + 1) % 4;
          if (stepIdx === 0) cycles += 1;
          secLeft = 4;
        }
        const orb = document.getElementById("breath-orb");
        const ph = document.getElementById("breath-phase");
        const sc = document.getElementById("bg-sec");
        const cy = document.getElementById("bg-cycles");
        if (orb && ph && sc && cy) {
          ph.textContent = steps[stepIdx].label;
          orb.style.transform = `scale(${steps[stepIdx].scale})`;
          sc.textContent = `${secLeft}s`;
          cy.textContent = String(cycles);
        }
      }, 1000);
      return;
    }

    // 2. MEMORY MATCH (12-Card 4x3 with Moves & Timer)
    if (name === "Memory Match") {
      const icons = ["🌟", "🌱", "🎯", "💡", "🦋", "🔮", "🌟", "🌱", "🎯", "💡", "🦋", "🔮"].sort(() => Math.random() - 0.5);
      let flipped = [];
      let matched = 0;
      let moves = 0;
      let locked = false;
      modalBody.innerHTML = `
        <div class="mq-game-hud"><span>Pairs: <strong id="mm-pairs">0/6</strong></span><span>Moves: <strong id="mm-moves">0</strong></span></div>
        <div class="memory-grid">${icons.map((_, i) => `<button type="button" class="memory-tile" data-idx="${i}">?</button>`).join("")}</div>`;
      modalBody.querySelector(".memory-grid").addEventListener("click", (e) => {
        const tile = e.target.closest(".memory-tile");
        if (!tile || locked || tile.dataset.done || flipped.includes(tile)) return;
        tile.textContent = icons[Number(tile.dataset.idx)];
        flipped.push(tile);
        if (flipped.length === 2) {
          moves += 1;
          document.getElementById("mm-moves").textContent = String(moves);
          const [a, b] = flipped;
          if (a.textContent === b.textContent) {
            a.dataset.done = "1";
            b.dataset.done = "1";
            a.classList.add("matched");
            b.classList.add("matched");
            matched += 1;
            document.getElementById("mm-pairs").textContent = `${matched}/6`;
            flipped = [];
            if (matched === 6) window.showToast(`Solved in ${moves} moves!`);
          } else {
            locked = true;
            setTimeout(() => {
              a.textContent = "?";
              b.textContent = "?";
              flipped = [];
              locked = false;
            }, 520);
          }
        }
      });
      return;
    }

    // 3. COLOR CONNECT (Neon Simon Sequence Memory)
    if (name === "Color Connect") {
      const colors = [
        { id: 0, bg: "#6366f1", name: "Indigo" },
        { id: 1, bg: "#10b981", name: "Emerald" },
        { id: 2, bg: "#f59e0b", name: "Amber" },
        { id: 3, bg: "#ec4899", name: "Pink" },
      ];
      let seq = [];
      let userStep = 0;
      let accepting = false;

      modalBody.innerHTML = `
        <div class="mq-game-hud"><span>Level: <strong id="cc-lvl">0</strong></span><span id="cc-status">Press Start to watch pattern</span></div>
        <div class="simon-grid">
          ${colors.map((c) => `<button type="button" class="simon-pad" data-pad="${c.id}" style="background:${c.bg};color:${c.bg};"></button>`).join("")}
        </div>
        <div style="text-align:center;"><button id="cc-start" type="button" class="btn btn-primary btn-sm">Start Sequence</button></div>`;

      const pads = modalBody.querySelectorAll(".simon-pad");
      const statusEl = document.getElementById("cc-status");
      const lvlEl = document.getElementById("cc-lvl");

      function flashPad(id, ms = 380) {
        const p = modalBody.querySelector(`.simon-pad[data-pad="${id}"]`);
        if (!p) return;
        p.classList.add("lit");
        setTimeout(() => p.classList.remove("lit"), ms);
      }

      function nextRound() {
        accepting = false;
        userStep = 0;
        seq.push(Math.floor(Math.random() * 4));
        lvlEl.textContent = String(seq.length);
        statusEl.textContent = "Watch carefully...";
        seq.forEach((id, i) => {
          setTimeout(() => {
            flashPad(id);
            if (i === seq.length - 1) {
              setTimeout(() => {
                accepting = true;
                statusEl.textContent = "Your turn! Repeat sequence";
              }, 420);
            }
          }, (i + 1) * 560);
        });
      }

      document.getElementById("cc-start").addEventListener("click", () => {
        seq = [];
        nextRound();
      });

      pads.forEach((p) => {
        p.addEventListener("click", () => {
          if (!accepting) return;
          const id = Number(p.dataset.pad);
          flashPad(id, 220);
          if (id === seq[userStep]) {
            userStep += 1;
            if (userStep === seq.length) {
              accepting = false;
              statusEl.textContent = "Nice! Next level...";
              setTimeout(nextRound, 650);
            }
          } else {
            accepting = false;
            statusEl.textContent = `Oops! Reached Level ${seq.length}. Press Start to retry.`;
            seq = [];
          }
        });
      });
      return;
    }

    // 4. WORD QUEST (Word Unscramble Puzzle with Clickable Letter Tiles)
    if (name === "Word Quest") {
      const bank = [
        { word: "FOCUS", hint: "Deep attention on one task" },
        { word: "ORBIT", hint: "Curved cosmic path" },
        { word: "BLOOM", hint: "When your focus seed grows" },
        { word: "PYTHON", hint: "Language powering LIFEOS ML" },
        { word: "CLARITY", hint: "Clear and calm thinking" },
        { word: "SERENE", hint: "Peaceful and untroubled" },
        { word: "GROWTH", hint: "Steady personal progress" },
      ];
      let idx = Math.floor(Math.random() * bank.length);
      let streak = 0;
      let currentGuess = "";

      function renderWord() {
        const entry = bank[idx];
        const scrambled = entry.word.split("").sort(() => Math.random() - 0.5);
        if (scrambled.join("") === entry.word) scrambled.reverse();
        const blanks = entry.word.split("").map(() => "_").join(" ");
        currentGuess = "";
        modalBody.innerHTML = `
          <div class="mq-game-hud"><span>Streak: <strong id="wq-streak">${streak}</strong></span><span>Hint: ${entry.hint}</span></div>
          <div style="text-align:center;">
            <div id="wq-answer" style="min-height:42px;font-size:24px;font-weight:800;letter-spacing:0.22em;color:var(--brand-primary);margin:8px 0;">${blanks}</div>
            <div class="wq-letters">${scrambled.map((ch, i) => `<button type="button" class="wq-tile" data-ch="${ch}" data-li="${i}">${ch}</button>`).join("")}</div>
            <div style="display:flex;justify-content:center;gap:8px;margin-top:10px;">
              <button id="wq-clear" type="button" class="btn btn-secondary btn-sm">Clear</button>
              <button id="wq-skip" type="button" class="btn btn-ghost btn-sm">Skip Word</button>
            </div>
          </div>`;
        modalBody.querySelectorAll(".wq-tile").forEach((btn) => {
          btn.addEventListener("click", () => {
            btn.disabled = true;
            currentGuess += btn.dataset.ch;
            document.getElementById("wq-answer").textContent = currentGuess;
            if (currentGuess.length === entry.word.length) {
              if (currentGuess === entry.word) {
                streak += 1;
                window.showToast(`Correct! ${entry.word}`);
                idx = (idx + 1) % bank.length;
                setTimeout(renderWord, 550);
              } else {
                window.showToast("Not quite — try clearing and reordering!");
              }
            }
          });
        });
        document.getElementById("wq-clear").addEventListener("click", () => {
          currentGuess = "";
          document.getElementById("wq-answer").textContent = blanks;
          modalBody.querySelectorAll(".wq-tile").forEach((b) => (b.disabled = false));
        });
        document.getElementById("wq-skip").addEventListener("click", () => {
          idx = (idx + 1) % bank.length;
          renderWord();
        });
      }
      renderWord();
      return;
    }

    // 5. NUMBER PUZZLE (Classic 3x3 Sliding 8-Puzzle)
    if (name === "Number Puzzle") {
      let board = [1, 2, 3, 4, 5, 6, 7, 8, 0];
      let moves = 0;

      function shuffleBoard() {
        board = [1, 2, 3, 4, 5, 6, 7, 8, 0];
        // Perform 35 random valid moves from solved state -> guaranteed solvable!
        let empty = 8;
        for (let k = 0; k < 35; k++) {
          const r = Math.floor(empty / 3), c = empty % 3;
          const nbrs = [];
          if (r > 0) nbrs.push(empty - 3);
          if (r < 2) nbrs.push(empty + 3);
          if (c > 0) nbrs.push(empty - 1);
          if (c < 2) nbrs.push(empty + 1);
          const pick = nbrs[Math.floor(Math.random() * nbrs.length)];
          [board[empty], board[pick]] = [board[pick], board[empty]];
          empty = pick;
        }
        moves = 0;
      }

      function renderBoard() {
        const solved = board.every((v, i) => (i === 8 ? v === 0 : v === i + 1));
        modalBody.innerHTML = `
          <div class="mq-game-hud"><span>Moves: <strong>${moves}</strong></span><span>${solved ? "🎉 Solved!" : "Order tiles 1 to 8"}</span></div>
          <div class="np-grid">
            ${board
              .map((val, i) =>
                val === 0
                  ? `<div class="np-tile empty"></div>`
                  : `<button type="button" class="np-tile ${val === i + 1 ? "correct" : ""}" data-pos="${i}">${val}</button>`
              )
              .join("")}
          </div>
          <div style="text-align:center;"><button id="np-shuffle" type="button" class="btn btn-secondary btn-sm">Shuffle Puzzle</button></div>`;

        modalBody.querySelectorAll("[data-pos]").forEach((btn) => {
          btn.addEventListener("click", () => {
            const pos = Number(btn.dataset.pos);
            const empty = board.indexOf(0);
            const r1 = Math.floor(pos / 3), c1 = pos % 3;
            const r2 = Math.floor(empty / 3), c2 = empty % 3;
            if (Math.abs(r1 - r2) + Math.abs(c1 - c2) === 1) {
              [board[pos], board[empty]] = [board[empty], board[pos]];
              moves += 1;
              renderBoard();
            }
          });
        });
        document.getElementById("np-shuffle").addEventListener("click", () => {
          shuffleBoard();
          renderBoard();
        });
      }
      shuffleBoard();
      renderBoard();
      return;
    }

    // 6. ZEN GARDEN (Interactive Canvas Ripple & Firefly Garden)
    if (name === "Zen Garden") {
      modalBody.innerHTML = `
        <div class="mq-game-hud"><span>Click or drag to create calm ripples</span><button id="zen-clear" type="button" class="btn btn-ghost btn-sm">Clear</button></div>
        <canvas id="zen-canvas" class="zen-canvas" width="490" height="240"></canvas>`;
      const canvas = document.getElementById("zen-canvas");
      const ctx = canvas.getContext("2d");
      let ripples = [];
      const fireflies = Array.from({ length: 16 }, () => ({
        x: Math.random() * 490,
        y: Math.random() * 240,
        vx: (Math.random() - 0.5) * 0.6,
        vy: (Math.random() - 0.5) * 0.6,
        r: 1.5 + Math.random() * 2,
      }));

      function spawn(e) {
        const rect = canvas.getBoundingClientRect();
        const x = ((e.clientX - rect.left) / rect.width) * canvas.width;
        const y = ((e.clientY - rect.top) / rect.height) * canvas.height;
        ripples.push({ x, y, r: 4, alpha: 0.9, hue: Math.random() > 0.5 ? "167,139,250" : "52,211,153" });
      }
      canvas.addEventListener("pointerdown", spawn);
      canvas.addEventListener("pointermove", (e) => { if (e.buttons === 1) spawn(e); });
      document.getElementById("zen-clear").addEventListener("click", () => (ripples = []));

      function draw() {
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        fireflies.forEach((f) => {
          f.x = (f.x + f.vx + 490) % 490;
          f.y = (f.y + f.vy + 240) % 240;
          ctx.beginPath();
          ctx.arc(f.x, f.y, f.r, 0, Math.PI * 2);
          ctx.fillStyle = "rgba(253, 224, 71, 0.72)";
          ctx.fill();
        });
        ripples = ripples.filter((rp) => rp.alpha > 0.02);
        ripples.forEach((rp) => {
          rp.r += 1.4;
          rp.alpha *= 0.965;
          ctx.beginPath();
          ctx.arc(rp.x, rp.y, rp.r, 0, Math.PI * 2);
          ctx.strokeStyle = `rgba(${rp.hue}, ${rp.alpha})`;
          ctx.lineWidth = 2;
          ctx.stroke();
        });
        activeRaf = requestAnimationFrame(draw);
      }
      draw();
      return;
    }

    // 7. FOCUS REFLEX (30-Second Target Precision)
    if (name === "Focus Reflex") {
      let hits = 0;
      let timeLeft = 30;
      modalBody.innerHTML = `
        <div class="mq-game-hud"><span>Hits: <strong id="rf-hits">0</strong></span><span>Time: <strong id="rf-time">30s</strong></span></div>
        <div id="rf-arena" class="reflex-arena"><button id="rf-target" type="button" class="reflex-target" style="left:50%;top:50%;">🎯</button></div>`;
      const arena = document.getElementById("rf-arena");
      const target = document.getElementById("rf-target");
      target.addEventListener("click", () => {
        if (timeLeft <= 0) return;
        hits += 1;
        document.getElementById("rf-hits").textContent = String(hits);
        target.style.left = `${12 + Math.random() * 76}%`;
        target.style.top = `${16 + Math.random() * 68}%`;
      });
      activeInterval = setInterval(() => {
        timeLeft -= 1;
        const el = document.getElementById("rf-time");
        if (el) el.textContent = `${Math.max(0, timeLeft)}s`;
        if (timeLeft <= 0) {
          clearLoops();
          arena.innerHTML = `<div style="height:100%;display:grid;place-items:center;text-align:center;padding:16px;"><div><div style="font-size:20px;font-weight:800;margin-bottom:8px;">🎯 ${hits} hits in 30s!</div><button id="rf-retry" type="button" class="btn btn-primary btn-sm">Play Again</button></div></div>`;
          document.getElementById("rf-retry").addEventListener("click", () => openActivity("Focus Reflex"));
        }
      }, 1000);
      return;
    }

    // 8. QUICK MATH SPRINT (30-Second Rapid Arithmetic)
    if (name === "Math Sprint") {
      let score = 0;
      let timeLeft = 30;
      let ans = 0;
      modalBody.innerHTML = `
        <div class="mq-game-hud"><span>Score: <strong id="ms-score">0</strong></span><span>Time: <strong id="ms-time">30s</strong></span></div>
        <div id="ms-stage" style="text-align:center;padding:12px 0;"></div>`;
      const stage = document.getElementById("ms-stage");

      function nextEq() {
        if (timeLeft <= 0) return;
        const a = 3 + Math.floor(Math.random() * 14);
        const b = 2 + Math.floor(Math.random() * 12);
        ans = a + b;
        const opts = [ans, ans + 2, ans - 1, ans + 4].sort(() => Math.random() - 0.5);
        stage.innerHTML = `
          <div style="font-size:30px;font-weight:800;margin-bottom:16px;">${a} + ${b} = ?</div>
          <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;max-width:260px;margin:0 auto;">
            ${opts.map((v) => `<button type="button" class="btn btn-secondary" data-mval="${v}">${v}</button>`).join("")}
          </div>`;
        stage.querySelectorAll("[data-mval]").forEach((btn) => {
          btn.addEventListener("click", () => {
            if (timeLeft <= 0) return;
            if (Number(btn.dataset.mval) === ans) {
              score += 1;
              document.getElementById("ms-score").textContent = String(score);
              nextEq();
            } else {
              window.showToast(`Try again — ${a} + ${b} = ${ans}`);
              nextEq();
            }
          });
        });
      }
      nextEq();
      activeInterval = setInterval(() => {
        timeLeft -= 1;
        const el = document.getElementById("ms-time");
        if (el) el.textContent = `${Math.max(0, timeLeft)}s`;
        if (timeLeft <= 0) {
          clearLoops();
          stage.innerHTML = `<div style="font-size:20px;font-weight:800;margin-bottom:10px;">⚡ Sprint Complete! Score: ${score}</div><button id="ms-retry" type="button" class="btn btn-primary btn-sm">Play Again</button>`;
          document.getElementById("ms-retry").addEventListener("click", () => openActivity("Math Sprint"));
        }
      }, 1000);
      return;
    }

    // 9. GRATITUDE JOURNAL
    if (name === "Gratitude Journal") {
      modalBody.innerHTML = `
        <p style="font-size:13px;color:var(--text-muted);margin-top:0;">Write 3 small things you appreciate today:</p>
        <input id="grat-1" class="input-field" style="margin-bottom:8px;" placeholder="1. Something that went well..." />
        <input id="grat-2" class="input-field" style="margin-bottom:8px;" placeholder="2. Someone or something helpful..." />
        <input id="grat-3" class="input-field" style="margin-bottom:12px;" placeholder="3. One thing you look forward to..." />
        <button id="grat-save" type="button" class="btn btn-primary btn-sm">Save Reflection</button>`;
      document.getElementById("grat-save").addEventListener("click", async () => {
        const vals = [1, 2, 3].map((n) => document.getElementById(`grat-${n}`).value.trim()).filter(Boolean);
        if (!vals.length) return;
        await fetch("/api/mood/checkin", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ mood: "Calm", custom_note: `Gratitude: ${vals.join("; ")}` }),
        });
        window.showToast("Saved to your mood log!");
        closeModal();
        loadOverview();
      });
      return;
    }

    // 10. POSITIVE AFFIRMATIONS
    const list = [
      "I am capable of learning difficult things step by step.",
      "Every focused 20-minute session moves me forward.",
      "Rest is not quitting — it's recharging for clarity.",
      "My curiosity and consistency are my biggest strengths.",
    ];
    let i = 0;
    modalBody.innerHTML = `
      <div style="text-align:center;padding:18px;">
        <div id="aff-text" style="font-size:17px;font-weight:700;margin-bottom:16px;">"${list[0]}"</div>
        <button id="aff-next" type="button" class="btn btn-primary btn-sm">Next Affirmation &rarr;</button>
      </div>`;
    document.getElementById("aff-next").addEventListener("click", () => {
      i = (i + 1) % list.length;
      document.getElementById("aff-text").textContent = `"${list[i]}"`;
    });
  }

  async function loadOverview() {
    const res = await fetch("/api/mood/overview");
    if (!res.ok) return;
    const data = await res.json();
    document.getElementById("mq-latest-mood").textContent = data.latest_mood;
    document.getElementById("mq-latest-emoji").textContent = emojiMap[data.latest_mood] || "🙂";

    const countsEl = document.getElementById("mq-counts-list");
    const entries = Object.entries(data.counts);
    countsEl.innerHTML = entries.length
      ? entries
          .slice(0, 4)
          .map(([m, c]) => `<div class="mq-count-row"><span>${emojiMap[m] || "🙂"} ${m}</span><strong>${c}</strong></div>`)
          .join("")
      : '<div style="font-size:12.5px;color:var(--text-muted);">No mood check-ins yet.</div>';

    const trendEl = document.getElementById("mq-trend-chart");
    const logs = (data.logs || []).slice().reverse();
    if (!logs.length) {
      trendEl.innerHTML = '<div style="font-size:12.5px;color:var(--text-muted);">Check in your mood to see your recent trend curve.</div>';
      return;
    }

    const moodY = { Happy: 20, Calm: 32, Neutral: 52, Tired: 68, Anxious: 78, Stressed: 86, Sad: 92 };
    const pts = logs.map((l, idx) => {
      const x = logs.length === 1 ? 140 : 24 + (idx * 252) / (logs.length - 1);
      const y = moodY[l.mood] || 52;
      return { x, y, emoji: emojiMap[l.mood] || "🙂", mood: l.mood };
    });
    const polyline = pts.map((p) => `${p.x},${p.y}`).join(" ");
    trendEl.innerHTML = `
      <svg viewBox="0 0 300 112" style="width:100%;height:112px;">
        <polyline fill="none" stroke="var(--brand-primary)" stroke-width="2.5" points="${polyline}" />
        ${pts.map((p) => `<circle cx="${p.x}" cy="${p.y}" r="11" fill="var(--bg-surface)" stroke="var(--brand-primary)" stroke-width="2"/><text x="${p.x}" y="${p.y + 4}" text-anchor="middle" font-size="11">${p.emoji}</text>`).join("")}
      </svg>`;
  }

  loadOverview();
})();
