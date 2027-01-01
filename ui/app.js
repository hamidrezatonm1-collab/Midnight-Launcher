/* ===== MY HUB v3.0.0 — Unified Gaming Hub (PS5 Big Picture, Themes, DS4/Xbox, Cracked Scanner, HUD, Stats) ===== */
(() => {
  "use strict";

  const PLATFORM_LABELS = {
    steam: "Steam",
    epic: "Epic Games",
    ubisoft: "Ubisoft Connect",
    ea: "EA App",
    gog: "GOG",
    battlenet: "Battle.net",
    manual: "دستی / کرک‌شده",
    windows: "نصب‌شده ویندوز",
    portable: "Portable",
  };

  const STATUS_LABELS = {
    none: "بدون وضعیت",
    playing: "در حال بازی",
    completed: "تمام‌شده",
    backlog: "صف انتظار",
    on_hold: "متوقف‌شده",
    dropped: "رها‌شده",
  };

  const DEFAULT_SW_CATEGORIES = [
    "تدوین و گرافیک", "برنامه‌نویسی", "مرورگرها", "صوت و تصویر",
    "ارتباطی", "اداری و اسناد", "ابزار سیستم", "سایر",
  ];
  const DEFAULT_GAME_CATEGORIES = [
    "داستانی", "آنلاین", "ماشینی", "ورزشی / دونفره", "اکشن",
  ];

  const THEMES = [
    { id: "winter", name: "زمستون برفی ❄", desc: "یخی، آبی قطبی و برف لایو", swatch: "linear-gradient(135deg,#0284c7,#38bdf8,#e0f2fe)" },
    { id: "christmas", name: "کریسمس گیمینگ 🎄", desc: "زمردی، قرمز و برف زنده", swatch: "linear-gradient(135deg,#10b981,#fbbf24,#ef4444)" },
    { id: "purple", name: "Midnight Purple 🌙", desc: "بنفش نئونی کلاسیک", swatch: "linear-gradient(135deg,#7c3aed,#a855f7,#ec4899)" },
    { id: "cyberpunk", name: "Cyberpunk Neon ⚡", desc: "آبی سایبری و صورتی", swatch: "linear-gradient(135deg,#06b6d4,#facc15,#ec4899)" },
    { id: "custom", name: "تم سفارشی 🎨", desc: "ساخته شده با رنگ‌های دلخواه تو", swatch: "linear-gradient(135deg,#8b5cf6,#38bdf8,#f43f5e)" },
  ];

  const state = {
    appName: "Midnight Launcher",
    version: "1.0.0",
    items: [],
    runningIds: new Set(),
    settings: {},
    gamerProfile: null,
    wise: { installed: false, path: "", memory: {} },
    system: { cpu: 0, drives: [], power: { plans: [], active_guid: "" }, controller_tools: {}, wise_shutdown: {}, overlay_running: false },
    boostLogs: [],
    topProcesses: [],

    primaryTab: "games", // games | launchers | software | optimize
    optSubTab: "processes", // processes | tweaks | logs
    optData: null,
    isBoosted: false,
    filter: "all",
    platformFilter: "all",
    search: "",
    sort: "recent",
    view: "detail",
    selectedId: null,

    snowRaf: null,
    activeTheme: "christmas",
    fsOpen: false,
    fsIndex: 0,
    gpTimer: null,
    gpLastMove: 0,
    ctrlTimer: null,
    spIndex: 0,
    spItems: [],
  };

  const $ = (s) => document.querySelector(s);
  const $$ = (s) => Array.from(document.querySelectorAll(s));
  const toFa = (n) => (window.__ML_LANG === "en" ? String(n ?? "") : String(n ?? "").replace(/\d/g, (d) => "۰۱۲۳۴۵۶۷۸۹"[d]));
  const esc = (s) => String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

  const fmtPlaytime = (sec) => {
    sec = Number(sec || 0);
    if (window.__ML_LANG === "en") {
      if (sec <= 0) return "Not recorded";
      if (sec < 60) return "Less than 1 min";
      const h = Math.floor(sec / 3600), m = Math.floor((sec % 3600) / 60);
      if (h === 0) return `${m} min`;
      return m === 0 ? `${h}h` : `${h}h ${m}m`;
    }
    if (sec <= 0) return "ثبت نشده";
    if (sec < 60) return "کمتر از ۱ دقیقه";
    const h = Math.floor(sec / 3600), m = Math.floor((sec % 3600) / 60);
    if (h === 0) return `${toFa(m)} دقیقه`;
    return m === 0 ? `${toFa(h)} ساعت` : `${toFa(h)} ساعت و ${toFa(m)} دقیقه`;
  };
  const fmtDate = (ts) => {
    if (!ts) return window.__ML_LANG === "en" ? "Never" : "هرگز";
    try { return new Intl.DateTimeFormat(window.__ML_LANG === "en" ? "en-US" : "fa-IR", { year: "numeric", month: "short", day: "numeric" }).format(new Date(ts * 1000)); } catch { return "—"; }
  };
  const fmtTime = (ts) => {
    try { return new Intl.DateTimeFormat(window.__ML_LANG === "en" ? "en-US" : "fa-IR", { hour: "2-digit", minute: "2-digit" }).format(new Date(ts * 1000)); } catch { return ""; }
  };
  const fmtRamGB = (mb) => `${toFa((Number(mb || 0) / 1024).toFixed(1))} GB`;

  /* ===== Synthesized PS5-Style Web Audio SFX ===== */
  let audioCtx = null;
  function playSfx(kind = "move") {
    if (state.settings.sfx_enabled === false) return;
    try {
      if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
      if (audioCtx.state === "suspended") audioCtx.resume();
      const now = audioCtx.currentTime;
      const osc = audioCtx.createOscillator();
      const gain = audioCtx.createGain();
      osc.connect(gain); gain.connect(audioCtx.destination);
      if (kind === "move") {
        osc.type = "sine"; osc.frequency.setValueAtTime(520, now); osc.frequency.exponentialRampToValueAtTime(760, now + 0.05);
        gain.gain.setValueAtTime(0.035, now); gain.gain.exponentialRampToValueAtTime(0.001, now + 0.06);
        osc.start(now); osc.stop(now + 0.065);
      } else if (kind === "confirm") {
        osc.type = "triangle"; osc.frequency.setValueAtTime(587, now); osc.frequency.setValueAtTime(880, now + 0.06);
        gain.gain.setValueAtTime(0.055, now); gain.gain.exponentialRampToValueAtTime(0.001, now + 0.16);
        osc.start(now); osc.stop(now + 0.17);
      } else if (kind === "launch") {
        osc.type = "triangle"; osc.frequency.setValueAtTime(320, now); osc.frequency.exponentialRampToValueAtTime(980, now + 0.28);
        gain.gain.setValueAtTime(0.075, now); gain.gain.exponentialRampToValueAtTime(0.001, now + 0.34);
        osc.start(now); osc.stop(now + 0.36);
      } else if (kind === "boost") {
        osc.type = "sine"; osc.frequency.setValueAtTime(660, now); osc.frequency.exponentialRampToValueAtTime(1320, now + 0.2);
        gain.gain.setValueAtTime(0.05, now); gain.gain.exponentialRampToValueAtTime(0.001, now + 0.26);
        osc.start(now); osc.stop(now + 0.27);
      }
    } catch {}
  }

  /* ===== Gamepad Haptic Rumble ===== */
  function rumble(strong = 0.5, weak = 0.35, duration = 180) {
    try {
      const pads = navigator.getGamepads ? navigator.getGamepads() : [];
      for (const gp of pads) {
        if (gp && gp.vibrationActuator && gp.vibrationActuator.playEffect) {
          gp.vibrationActuator.playEffect("dual-rumble", {
            startDelay: 0, duration, weakMagnitude: weak, strongMagnitude: strong,
          }).catch(() => {});
        }
      }
    } catch {}
  }

  function openInAppPicker(kind = "folder", startPath = "") {
    return new Promise((resolve) => {
      const backdrop = $("#picker-backdrop");
      const box = $("#picker-box");
      if (!backdrop || !box) return resolve("");
      if (state.dialogOpen) return resolve("");
      state.dialogOpen = true;

      const isFolder = kind === "folder";
      const titleMap = {
        folder: "📁 انتخاب پوشه (داخل لانچر)",
        exe: "⚙ انتخاب فایل اجرایی (.exe / .lnk)",
        image: "🖼 انتخاب تصویر (.png / .jpg / .webp)",
        update: "📦 انتخاب فایل آپدیت (.exe / .zip)",
      };
      let currentDir = startPath || "";
      let parentDir = "";
      let selectedPath = "";
      let lastData = { shortcuts: [], dirs: [], files: [] };

      const finish = (val) => {
        backdrop.classList.add("hidden");
        box.innerHTML = "";
        state.dialogOpen = false;
        window.removeEventListener("keydown", onEsc, true);
        resolve(val || "");
      };
      const onEsc = (e) => {
        if (e.key === "Escape") { e.stopPropagation(); e.preventDefault(); finish(""); }
      };
      window.addEventListener("keydown", onEsc, true);

      box.innerHTML = `
        <div class="modal-header">
          <h2>${titleMap[kind] || "انتخاب"}</h2>
          <button class="icon-btn" id="pk-close" title="بستن">✕</button>
        </div>
        <div class="picker-chips" id="pk-chips"></div>
        <div style="display:flex; gap:6px; align-items:center;">
          <button class="btn btn-glass" id="pk-up" style="padding:7px 10px;" title="پوشه قبلی">↑ بالا</button>
          <input id="pk-path" class="input" dir="ltr" placeholder="درایوها (مثلاً D:\\Games)" style="flex:1; padding:7px 10px;" />
          <input id="pk-filter" class="input" placeholder="فیلتر اسم..." style="width:140px; padding:7px 10px;" />
        </div>
        <div class="picker-list" id="pk-list"><div class="muted" style="padding:18px; text-align:center;">در حال بارگذاری...</div></div>
        <div class="modal-footer" style="justify-content:space-between; margin-top:2px;">
          <div class="muted" id="pk-sel-lbl" dir="ltr" style="max-width:410px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">${isFolder ? "یک پوشه را باز یا انتخاب کن" : "یک فایل را انتخاب کن"}</div>
          <div style="display:flex; gap:8px;">
            <button class="btn btn-glass" id="pk-cancel">انصراف</button>
            <button class="btn btn-primary" id="pk-confirm">${isFolder ? "✅ انتخاب همین پوشه" : "✅ انتخاب فایل"}</button>
          </div>
        </div>
      `;
      backdrop.classList.remove("hidden");

      const updateSelLabel = () => {
        const lbl = box.querySelector("#pk-sel-lbl");
        const btn = box.querySelector("#pk-confirm");
        const activeVal = selectedPath || (isFolder ? currentDir : "");
        lbl.textContent = activeVal || (isFolder ? "ابتدا وارد یک پوشه شو یا یکی را انتخاب کن" : "هنوز فایلی انتخاب نشده");
        btn.disabled = !activeVal;
      };

      const renderList = () => {
        const q = (box.querySelector("#pk-filter").value || "").trim().toLowerCase();
        const listEl = box.querySelector("#pk-list");
        const dirs = (lastData.dirs || []).filter((d) => !q || d.name.toLowerCase().includes(q));
        const files = (lastData.files || []).filter((f) => !q || f.name.toLowerCase().includes(q));
        const rows = [];
        dirs.forEach((d) => {
          const isSel = selectedPath === d.path;
          rows.push(`<button type="button" class="picker-row ${isSel ? "selected" : ""}" data-ptype="dir" data-ppath="${esc(d.path)}"><span class="picker-row-left"><span>${lastData.is_root ? "💽" : "📁"}</span><span class="picker-row-name">${esc(d.name)}</span></span><span class="muted" style="font-size:11px;">${isFolder ? "کلیک: انتخاب • دابل‌کلیک: باز" : "باز کردن"}</span></button>`);
        });
        files.forEach((f) => {
          const isSel = selectedPath === f.path;
          rows.push(`<button type="button" class="picker-row ${isSel ? "selected" : ""}" data-ptype="file" data-ppath="${esc(f.path)}"><span class="picker-row-left"><span>${kind === "image" ? "🖼" : "📄"}</span><span class="picker-row-name">${esc(f.name)}</span></span><span class="muted" style="font-size:11px;">${f.size_kb >= 1024 ? `${toFa((f.size_kb / 1024).toFixed(1))} MB` : `${toFa(f.size_kb)} KB`}</span></button>`);
        });
        listEl.innerHTML = rows.join("") || `<div class="muted" style="padding:20px; text-align:center;">موردی در این پوشه یافت نشد.</div>`;

        listEl.querySelectorAll(".picker-row").forEach((row) => {
          row.addEventListener("click", () => {
            const p = row.dataset.ppath;
            const tp = row.dataset.ptype;
            if (tp === "file") {
              selectedPath = p;
              listEl.querySelectorAll(".picker-row").forEach((r) => r.classList.toggle("selected", r === row));
              updateSelLabel();
            } else if (isFolder) {
              selectedPath = p;
              listEl.querySelectorAll(".picker-row").forEach((r) => r.classList.toggle("selected", r === row));
              updateSelLabel();
            } else {
              loadDir(p);
            }
          });
          row.addEventListener("dblclick", () => {
            const p = row.dataset.ppath;
            if (row.dataset.ptype === "dir") loadDir(p);
            else finish(p);
          });
        });
      };

      const loadDir = async (dir) => {
        const listEl = box.querySelector("#pk-list");
        listEl.innerHTML = `<div class="muted" style="padding:18px; text-align:center;">در حال بارگذاری...</div>`;
        const res = await fetch(`/api/fs/list?path=${encodeURIComponent(dir || "")}&kind=${encodeURIComponent(kind)}`).then((r) => r.json()).catch(() => ({ ok: false }));
        if (!res.ok) {
          toast("خطا در خواندن پوشه", res.error || "", "error");
          if (dir) return loadDir("");
          return;
        }
        lastData = res;
        currentDir = res.current || "";
        parentDir = res.parent || "";
        selectedPath = "";
        box.querySelector("#pk-path").value = currentDir;
        box.querySelector("#pk-filter").value = "";
        box.querySelector("#pk-up").disabled = !!res.is_root;

        const chips = box.querySelector("#pk-chips");
        chips.innerHTML = `<button type="button" class="picker-chip" data-chip="">🖥 درایوها</button>` +
          (res.shortcuts || []).map((sc) => `<button type="button" class="picker-chip" data-chip="${esc(sc.path)}">${esc(sc.label)}</button>`).join("");
        chips.querySelectorAll("[data-chip]").forEach((ch) => ch.addEventListener("click", () => loadDir(ch.dataset.chip)));

        renderList();
        updateSelLabel();
      };

      box.querySelector("#pk-close").addEventListener("click", () => finish(""));
      box.querySelector("#pk-cancel").addEventListener("click", () => finish(""));
      box.querySelector("#pk-up").addEventListener("click", () => loadDir(parentDir));
      box.querySelector("#pk-filter").addEventListener("input", renderList);
      box.querySelector("#pk-path").addEventListener("keydown", (e) => {
        if (e.key === "Enter") loadDir(e.target.value.trim());
      });
      box.querySelector("#pk-confirm").addEventListener("click", () => {
        const val = selectedPath || (isFolder ? currentDir : "");
        if (val) finish(val);
      });
      let modalMouseDownOnBackdrop = false;
      backdrop.onmousedown = (e) => { modalMouseDownOnBackdrop = (e.target === backdrop); };
      backdrop.onclick = (e) => {
        if (modalMouseDownOnBackdrop && e.target === backdrop) finish("");
        modalMouseDownOnBackdrop = false;
      };

      loadDir(startPath);
    });
  }

  async function api(url, opts = {}) {
    if (String(url).startsWith("/api/pick_file")) {
      const m = String(url).match(/kind=([a-z]+)/i);
      const kind = m ? m[1].toLowerCase() : "exe";
      const chosen = await openInAppPicker(kind, "");
      return { ok: true, path: chosen };
    }
    const res = await fetch(url, { headers: { "Content-Type": "application/json" }, ...opts });
    return res.json();
  }

  function toast(title, msg = "", type = "success", ttl = 4000) {
    const wrap = $("#toast-container");
    const el = document.createElement("div");
    el.className = `toast ${type}`;
    el.innerHTML = `<div class="toast-title">${esc(title)}</div>${msg ? `<div class="toast-msg">${esc(msg)}</div>` : ""}`;
    wrap.appendChild(el);
    setTimeout(() => { el.style.opacity = "0"; el.style.transform = "translateY(10px)"; setTimeout(() => el.remove(), 220); }, ttl);
  }

  function allCategoriesFor(kind) {
    const base = kind === "game" ? DEFAULT_GAME_CATEGORIES : DEFAULT_SW_CATEGORIES;
    const key = kind === "game" ? "custom_game_categories" : "custom_categories";
    const custom = Array.isArray(state.settings[key]) ? state.settings[key] : [];
    return Array.from(new Set([...base, ...custom].map((x) => String(x || "").trim()).filter(Boolean)));
  }

  function updateClockCountdown() {
    const el = $("#clock-countdown-pill");
    if (!el) return;
    const now = new Date();
    const dateStr = new Intl.DateTimeFormat("fa-IR", { weekday: "short", month: "short", day: "numeric" }).format(now);
    const timeStr = new Intl.DateTimeFormat("fa-IR", { hour: "2-digit", minute: "2-digit" }).format(now);
    let extra = "";
    if ((state.settings.theme || "christmas") === "christmas") {
      const target = new Date(now.getFullYear(), 11, 25);
      if (now > target) target.setFullYear(now.getFullYear() + 1);
      const days = Math.max(0, Math.ceil((target - now) / 86400000));
      extra = days === 0 ? " • 🎄 کریسمس مبارک!" : ` • 🎄 ${toFa(days)} روز تا کریسمس`;
    }
    el.textContent = `${dateStr} • ${timeStr}${extra}`;
  }

  function applyThemeSettings() {
    const s = state.settings;
    const theme = s.theme === "yalda" ? "winter" : (s.theme || "winter");
    state.activeTheme = theme;
    document.body.setAttribute("data-theme", theme);
    applyCustomThemeVars();
    const root = document.documentElement;
    root.style.setProperty("--bg-blur", `${Number(s.bg_blur ?? 14)}px`);
    root.style.setProperty("--bg-opacity", String(Number(s.bg_opacity ?? 42) / 100));
    const sizeMap = { small: "152px", medium: "192px", large: "238px" };
    const sz = s.card_size || "medium";
    root.style.setProperty("--card-w", sizeMap[sz] || "192px");
    if ($("#card-size-select")) $("#card-size-select").value = String(sz === "small" ? 1 : sz === "large" ? 3 : 2);
    if ($("#btn-sfx")) $("#btn-sfx").textContent = s.sfx_enabled === false ? "🔇" : "🔊";
    if ($("#btn-overlay")) $("#btn-overlay").classList.toggle("active-toggle", !!state.system.overlay_running);
    const badge = $("#auto-boost-badge");
    if (badge) badge.classList.toggle("hidden", state.primaryTab !== "games" || !(s.auto_boost_on_play || s.auto_boost_after_play));
    toggleSnow(s.snow_enabled !== false, theme);
    updateClockCountdown();
  }

  function toggleSnow(enabled, theme) {
    const canvas = $("#snow-canvas");
    if (!canvas) return;
    canvas.classList.toggle("hidden", !enabled);
    if (!enabled) { if (state.snowRaf) { cancelAnimationFrame(state.snowRaf); state.snowRaf = null; } return; }
    if (state.snowRaf) return;
    const ctx = canvas.getContext("2d");
    const resize = () => { canvas.width = window.innerWidth; canvas.height = window.innerHeight; };
    resize();
    window.addEventListener("resize", resize, { passive: true });
    const isWinter = state.activeTheme === "winter";
    const flakes = Array.from({ length: 68 }, (_, i) => ({
      x: Math.random() * canvas.width, y: Math.random() * canvas.height,
      r: (i % 3 === 0 ? 2.1 : 1.1) + Math.random() * 2.0,
      s: 0.65 + Math.random() * 1.5,
      w: 0.4 + Math.random() * 0.9,
      p: Math.random() * Math.PI * 2,
      a: 0.32 + Math.random() * 0.55,
    }));
    const colorMap = {
      winter: "224, 242, 254",
      christmas: "240, 249, 255",
      purple: "216, 180, 254",
      cyberpunk: "103, 232, 249",
      custom: "226, 232, 240",
    };
    let lastDraw = 0;
    const draw = (ts) => {
      if (state.settings.snow_enabled === false) { state.snowRaf = null; return; }
      if (!document.hidden && !state.fsOpen && ts - lastDraw >= 33) {
        lastDraw = ts;
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        const rgb = colorMap[state.activeTheme] || "240, 249, 255";
        const count = state.activeTheme === "winter" ? flakes.length : 34;
        for (let i = 0; i < count; i++) {
          const f = flakes[i];
          f.y += f.s * (state.activeTheme === "winter" ? 1.1 : 0.95);
          f.p += 0.025;
          f.x += Math.sin(f.p) * f.w;
          if (f.y > canvas.height + 8) { f.y = -10; f.x = Math.random() * canvas.width; }
          if (f.x > canvas.width + 8) f.x = -6;
          if (f.x < -8) f.x = canvas.width + 6;
          ctx.fillStyle = `rgba(${rgb}, ${f.a})`;
          ctx.beginPath();
          ctx.arc(f.x, f.y, f.r, 0, Math.PI * 2);
          ctx.fill();
        }
      }
      state.snowRaf = requestAnimationFrame(draw);
    };
    state.snowRaf = requestAnimationFrame(draw);
  }

  function updateBackgroundFor(item) {
    const bg = $("#bg-image");
    if (!bg) return;
    const url = item?.hero_url || item?.cover_url || "";
    bg.style.backgroundImage = url ? `url("${url}")` : "none";
  }

  function updateMiniRam(mem, cpu = null) {
    if (mem && mem.total_mb) {
      state.wise.memory = mem;
      const pct = Number(mem.percent || 0);
      $("#mini-ram-pct").textContent = `${toFa(pct)}٪`;
      $("#mini-ram-fill").style.width = `${Math.min(100, Math.max(2, pct))}%`;
      if ($("#fs-ram-pill")) $("#fs-ram-pill").textContent = `رم: ${toFa(pct)}٪`;
    }
    if (cpu !== null && cpu !== undefined) state.system.cpu = Number(cpu);
    const curCpu = state.system.cpu || 0;
    const curUsed = state.wise.memory?.used_mb || 0;
    $("#mini-ram-detail").textContent = `CPU ${toFa(curCpu)}٪ • ${fmtRamGB(curUsed)}`;
    if ($("#fs-cpu-pill")) $("#fs-cpu-pill").textContent = `CPU: ${toFa(curCpu)}٪`;
  }

  function itemsForCurrentTab() {
    if (state.primaryTab === "launchers") return state.items.filter((x) => x.kind === "launcher");
    if (state.primaryTab === "software") return state.items.filter((x) => x.kind === "software");
    return state.items.filter((x) => x.kind === "game" || !x.kind);
  }

  function filteredItems() {
    let list = itemsForCurrentTab();
    if (state.filter.startsWith("status:")) list = list.filter((x) => x.status === state.filter.slice(7));
    else if (state.filter.startsWith("cat:")) list = list.filter((x) => (x.category || "سایر") === state.filter.slice(4));
    if (state.platformFilter !== "all") list = list.filter((x) => x.platform === state.platformFilter);
    if (state.search.trim()) {
      const q = state.search.trim().toLowerCase();
      list = list.filter((x) => `${x.title} ${x.subtitle} ${x.genre} ${x.category} ${x.developer}`.toLowerCase().includes(q));
    }
    list.sort((a, b) => {
      switch (state.sort) {
        case "title": return a.title.localeCompare(b.title, "fa", { sensitivity: "base" });
        case "playtime": return (b.playtime_seconds || 0) - (a.playtime_seconds || 0);
        case "launches": return (b.launch_count || 0) - (a.launch_count || 0);
        case "rating": return (b.rating || 0) - (a.rating || 0);
        case "newest": return (b.created_at || 0) - (a.created_at || 0);
        default: return (b.last_played || 0) - (a.last_played || 0) || a.title.localeCompare(b.title);
      }
    });
    return list;
  }

  function renderPrimaryTabs() {
    const wrap = $("#primary-tabs");
    wrap.innerHTML = `
      <button class="primary-tab ${state.primaryTab === "games" ? "active" : ""}" data-ptab="games"><span>🎮</span><span>بازی‌ها</span></button>
      <button class="primary-tab ${state.primaryTab === "launchers" ? "active" : ""}" data-ptab="launchers"><span>🚀</span><span>لانچرها</span></button>
      <button class="primary-tab ${state.primaryTab === "software" ? "active" : ""}" data-ptab="software"><span>🧩</span><span>نرم‌افزارها</span></button>
      <button class="primary-tab ${state.primaryTab === "optimize" ? "active" : ""}" data-ptab="optimize"><span>⚡</span><span>بهینه سازی</span></button>
    `;
    wrap.querySelectorAll(".primary-tab").forEach((btn) => {
      btn.addEventListener("click", () => {
        playSfx("move");
        state.primaryTab = btn.dataset.ptab;
        state.filter = "all"; state.platformFilter = "all"; state.selectedId = null;
        renderAll();
      });
    });

    const scanBtn = $("#btn-scan"), crackBtn = $("#btn-cracked-scan");
    if (state.primaryTab === "launchers" || state.primaryTab === "optimize") {
      scanBtn.classList.add("hidden"); crackBtn.classList.add("hidden");
    } else if (state.primaryTab === "software") {
      scanBtn.classList.remove("hidden"); $("#btn-scan-label").textContent = "اسکن ویندوز";
      crackBtn.classList.add("hidden");
    } else {
      scanBtn.classList.remove("hidden"); $("#btn-scan-label").textContent = "اسکن بازی‌ها";
      crackBtn.classList.remove("hidden");
    }
  }

  function renderCategoryList(targetEl, kind, baseItems) {
    const key = kind === "game" ? "custom_game_categories" : "custom_categories";
    const customList = Array.isArray(state.settings[key]) ? state.settings[key] : [];
    allCategoriesFor(kind).forEach((cat) => {
      const isCustom = customList.includes(cat);
      const cnt = baseItems.filter((x) => (x.category || "") === cat).length;
      if (cnt === 0 && !isCustom) return;
      const btn = document.createElement("button");
      btn.className = `nav-item ${state.filter === `cat:${cat}` ? "active" : ""}`;
      btn.innerHTML = `<span class="nav-item-left"><span>${isCustom ? "🎄" : "📁"}</span><span>${esc(cat)}</span></span><span class="nav-count-wrap"><span class="nav-count">${toFa(cnt)}</span>${isCustom ? `<button class="cat-del-btn" data-del-cat="${esc(cat)}" title="حذف">×</button>` : ""}</span>`;
      btn.addEventListener("click", (e) => {
        if (e.target.closest("[data-del-cat]")) return;
        playSfx("move");
        state.filter = state.filter === `cat:${cat}` ? "all" : `cat:${cat}`;
        renderAll();
      });
      btn.querySelector("[data-del-cat]")?.addEventListener("click", async (e) => {
        e.stopPropagation();
        if (!confirm(`دسته‌بندی «${cat}» حذف شود؟`)) return;
        const next = customList.filter((c) => c !== cat);
        state.settings[key] = next;
        if (state.filter === `cat:${cat}`) state.filter = "all";
        await api("/api/settings", { method: "POST", body: JSON.stringify({ [key]: next }) });
        toast("دسته‌بندی حذف شد", cat); renderAll();
      });
      targetEl.appendChild(btn);
    });
    const addBtn = document.createElement("button");
    addBtn.className = "add-cat-btn";
    addBtn.textContent = kind === "game" ? "➕ دسته‌بندی بازی" : "➕ دسته‌بندی نرم‌افزار";
    addBtn.addEventListener("click", () => openAddCategoryModal(kind));
    targetEl.appendChild(addBtn);
  }

  function renderSidebar() {
    const fWrap = $("#sidebar-filters"), pWrap = $("#sidebar-platforms");
    const baseItems = itemsForCurrentTab();
    const makeNav = (label, icon, count, active, onClick) => {
      const btn = document.createElement("button");
      btn.className = `nav-item ${active ? "active" : ""}`;
      btn.innerHTML = `<span class="nav-item-left"><span>${icon}</span><span>${esc(label)}</span></span><span class="nav-count">${toFa(count)}</span>`;
      btn.addEventListener("click", () => { playSfx("move"); onClick(); });
      return btn;
    };
    fWrap.innerHTML = ""; pWrap.innerHTML = "";

    if (state.primaryTab === "games") {
      $("#filter-group-label").textContent = "وضعیت بازی‌ها";
      fWrap.appendChild(makeNav("همه بازی‌ها", "🎮", baseItems.length, state.filter === "all" && state.platformFilter === "all", () => { state.filter = "all"; state.platformFilter = "all"; renderAll(); }));
      fWrap.appendChild(makeNav("در حال بازی", "🔥", baseItems.filter((x) => x.status === "playing").length, state.filter === "status:playing", () => { state.filter = "status:playing"; renderAll(); }));
      fWrap.appendChild(makeNav("تمام‌شده", "✅", baseItems.filter((x) => x.status === "completed").length, state.filter === "status:completed", () => { state.filter = "status:completed"; renderAll(); }));
      fWrap.appendChild(makeNav("صف انتظار", "⏳", baseItems.filter((x) => x.status === "backlog").length, state.filter === "status:backlog", () => { state.filter = "status:backlog"; renderAll(); }));

      $("#platform-group-label").textContent = "پلتفرم و دسته";
      ["steam", "epic", "ubisoft", "ea", "gog", "manual"].forEach((p) => {
        const cnt = baseItems.filter((x) => x.platform === p).length;
        if (cnt === 0 && !["steam", "epic", "ubisoft", "ea"].includes(p)) return;
        pWrap.appendChild(makeNav(PLATFORM_LABELS[p] || p, "◈", cnt, state.platformFilter === p, () => { state.platformFilter = state.platformFilter === p ? "all" : p; renderAll(); }));
      });
      renderCategoryList(pWrap, "game", baseItems);
    } else if (state.primaryTab === "launchers") {
      $("#filter-group-label").textContent = "مدیریت دستی";
      fWrap.appendChild(makeNav("همه لانچرها", "🚀", baseItems.length, true, () => { state.platformFilter = "all"; renderAll(); }));
      $("#platform-group-label").textContent = "راهنما";
      const note = document.createElement("div");
      note.className = "muted";
      note.style.cssText = "padding:8px 10px; line-height:1.7; font-size:11.5px; background:rgba(255,255,255,0.04); border-radius:10px; border:1px solid var(--border);";
      note.textContent = "لانچرها اسکن خودکار ندارند و موارد حذف‌شده برنمی‌گردند.";
      pWrap.appendChild(note);
    } else if (state.primaryTab === "optimize") {
      $("#filter-group-label").textContent = "بهینه سازی (Game Booster)";
      fWrap.appendChild(makeNav("SPECIALS & EXPLORER", "⚡", (state.optData?.tweaks || []).length || 10, state.optSubTab === "specials" || !state.optSubTab, () => { state.optSubTab = "specials"; renderAll(); }));
      fWrap.appendChild(makeNav("PROCESSES", "🧩", (state.optData?.kill_apps || []).length, state.optSubTab === "processes", () => { state.optSubTab = "processes"; renderAll(); }));
      fWrap.appendChild(makeNav("SERVICES", "⚙", (state.optData?.services || []).length, state.optSubTab === "services", () => { state.optSubTab = "services"; renderAll(); }));
      fWrap.appendChild(makeNav("SYSTEM CLEAN", "🧹", (state.optData?.junk?.categories || []).length || 4, state.optSubTab === "clean", () => { state.optSubTab = "clean"; renderAll(); }));
      fWrap.appendChild(makeNav("HISTORY", "📊", (state.optData?.logs || []).length, state.optSubTab === "logs", () => { state.optSubTab = "logs"; renderAll(); }));
      $("#platform-group-label").textContent = "وضعیت فعلی";
      const note = document.createElement("div");
      note.className = "muted";
      note.style.cssText = "padding:8px 10px; line-height:1.7; font-size:11.5px; background:rgba(16,185,129,0.08); border-radius:10px; border:1px solid var(--border);";
      note.textContent = state.isBoosted ? "✅ BOOSTED — تمام تغییرات با RESTORE برمی‌گردند." : "آماده بهینه‌سازی سیستم برای اجرای روان‌تر بازی‌ها.";
      pWrap.appendChild(note);
    } else {
      $("#filter-group-label").textContent = "نرم‌افزارها";
      fWrap.appendChild(makeNav("همه نرم‌افزارها", "🧩", baseItems.length, state.filter === "all" && state.platformFilter === "all", () => { state.filter = "all"; state.platformFilter = "all"; renderAll(); }));
      fWrap.appendChild(makeNav("نسخه‌های Portable", "💼", baseItems.filter((x) => x.platform === "portable").length, state.platformFilter === "portable", () => { state.platformFilter = state.platformFilter === "portable" ? "all" : "portable"; renderAll(); }));
      $("#platform-group-label").textContent = "دسته‌بندی‌ها";
      renderCategoryList(pWrap, "software", baseItems);
    }
  }

  function updateHeading(list) {
    let title = state.primaryTab === "optimize" ? "بهینه سازی" : state.primaryTab === "launchers" ? "لانچرها" : state.primaryTab === "software" ? "نرم‌افزارها" : "بازی‌ها";
    if (state.primaryTab !== "optimize") {
      if (state.filter.startsWith("status:")) title = STATUS_LABELS[state.filter.slice(7)] || title;
      else if (state.filter.startsWith("cat:")) title = state.filter.slice(4);
      else if (state.platformFilter !== "all") title = PLATFORM_LABELS[state.platformFilter] || title;
    }
    $("#section-heading").textContent = title;
    $("#section-count").textContent = state.primaryTab === "optimize" ? (state.isBoosted ? "BOOSTED" : "READY") : toFa(list.length);
    $("#grid-size-wrap").classList.toggle("hidden", state.view !== "grid" || state.primaryTab === "optimize");
  }

  const fallbackIconHtml = (it) => `<div class="dl-icon-fallback" style="background:linear-gradient(135deg,${esc(it.accent_color || "#10b981")},#0f172a)">${esc((it.title || "?").trim().charAt(0).toUpperCase())}</div>`;
  const renderIcon = (it) => (it.icon_url ? `<img class="dl-icon" src="${it.icon_url}" alt="" />` : it.cover_url ? `<img class="dl-icon" src="${it.cover_url}" alt="" />` : fallbackIconHtml(it));

  function isItemRunning(id) {
    return state.runningIds && state.runningIds.has(Number(id));
  }
  function stopLabelFor(item) {
    if (!item) return "بستن بازی";
    return item.kind === "game" ? "بستن بازی" : item.kind === "launcher" ? "بستن لانچر" : "بستن نرم‌افزار";
  }
  function playLabelFor(item) {
    if (!item) return "اجرای بازی";
    return item.kind === "game" ? "اجرای بازی" : item.kind === "launcher" ? "باز کردن لانچر" : "اجرای نرم‌افزار";
  }
  function syncRunningIdsFromList(arr) {
    if (!Array.isArray(arr)) return false;
    const next = new Set(arr.map((x) => Number(x)));
    if (next.size === state.runningIds.size && [...next].every((x) => state.runningIds.has(x))) return false;
    state.runningIds = next;
    return true;
  }

  function renderDetailView(list, container) {
    if (!state.scrollPositions) state.scrollPositions = {};
    const detailKey = `detail:${state.primaryTab}`;
    const existingList = container.querySelector(".detail-list");
    const prevScroll = existingList ? existingList.scrollTop : (state.scrollPositions[detailKey] || 0);
    const sameTabKeepPanel = !!(existingList && existingList.dataset.tab === state.primaryTab);
    const existingPanel = container.querySelector(".detail-panel");
    const prevActiveId = state.lastDetailActiveId;

    if (!list.some((x) => x.id === state.selectedId)) state.selectedId = list[0]?.id ?? null;
    const active = list.find((x) => x.id === state.selectedId) || list[0];
    const prevPanelScroll = (sameTabKeepPanel && existingPanel && prevActiveId === active.id) ? existingPanel.scrollTop : 0;
    state.lastDetailActiveId = active.id;

    updateBackgroundFor(active);
    const isGame = active.kind === "game", isSw = active.kind === "software";
    const heroBg = active.hero_url || active.cover_url || "";
    const starsHtml = [1, 2, 3, 4, 5].map((n) => `<span class="star ${Math.round(active.rating || 0) >= n ? "filled" : ""}" data-rate="${n}">★</span>`).join("");

    const layout = document.createElement("div");
    layout.className = "detail-layout";
    const listEl = document.createElement("div");
    listEl.className = "detail-list glass";
    listEl.dataset.tab = state.primaryTab;
    let activeBtn = null;
    list.forEach((it) => {
      const b = document.createElement("button");
      const isAct = it.id === active.id;
      b.className = `dl-item ${isAct ? "active" : ""}`;
      if (isAct) activeBtn = b;
      b.innerHTML = `${renderIcon(it)}<div class="dl-text"><div class="dl-title">${esc(it.title)}</div><div class="dl-sub">${esc(PLATFORM_LABELS[it.platform] || it.category || "")} ${it.playtime_seconds ? "• " + fmtPlaytime(it.playtime_seconds) : ""}</div></div>`;
      b.addEventListener("click", () => {
        playSfx("move");
        state.scrollPositions[detailKey] = listEl.scrollTop;
        state.selectedId = it.id;
        renderDetailView(list, container);
      });
      b.addEventListener("dblclick", () => launchItem(it.id));
      listEl.appendChild(b);
    });
    listEl.addEventListener("scroll", () => { state.scrollPositions[detailKey] = listEl.scrollTop; }, { passive: true });

    const panel = document.createElement("div");
    panel.className = "detail-panel glass";
    panel.innerHTML = `
      <div class="hero-banner" style="background-image:${heroBg ? `url('${heroBg}')` : `linear-gradient(135deg,${esc(active.accent_color || "#065f46")},#050c09)`}">
        <div class="hero-content">
          ${active.cover_url ? `<img class="hero-poster" src="${active.cover_url}" alt="${esc(active.title)}" />` : ""}
          <div class="hero-info">
            ${active.logo_url ? `<img class="hero-logo" src="${active.logo_url}" alt="${esc(active.title)}" />` : `<div class="hero-title">${esc(active.title)}</div>`}
            <div class="hero-badges">
              <span class="badge badge-platform">${esc(PLATFORM_LABELS[active.platform] || active.platform)}</span>
              ${active.category ? `<span class="badge">${esc(active.category)}</span>` : ""}
              ${active.release_year ? `<span class="badge">${toFa(active.release_year)}</span>` : ""}
              ${isItemRunning(active.id) ? `<span class="badge badge-running"><span class="running-dot"></span>در حال اجرا</span>` : ""}
              ${isGame && active.status && active.status !== "none" ? `<span class="badge badge-status">${esc(STATUS_LABELS[active.status] || active.status)}</span>` : ""}
              ${(active.run_as_admin || active.kind === "software") ? `<span class="badge">🛡 ادمین</span>` : ""}
            </div>
            <div class="hero-actions">
              <button class="btn-play-main ${isItemRunning(active.id) ? "is-running" : (isSw ? "software-play" : "")}" id="dp-play">${isItemRunning(active.id) ? `■ ${stopLabelFor(active)}` : `▶ ${playLabelFor(active)}`}</button>
              <button class="btn btn-glass" id="dp-edit">✏️ ویرایش</button>
              ${isGame ? `<button class="btn btn-glass" id="dp-art-pick">🖼 انتخاب کاور</button>` : ""}
              ${isGame ? `<button class="btn btn-glass" id="dp-fps-design">🎯 تنظیم FPS</button>` : ""}
              ${isGame ? `<button class="btn btn-glass" id="dp-save-bkp">💾 بکاپ سیو</button>` : ""}
              <button class="btn btn-glass" id="dp-shortcut" title="ساخت شورتکات روی دسکتاپ (اجرا با Midnight Launcher)">🔗 شورتکات</button>
              <button class="btn btn-glass" id="dp-reveal" title="باز کردن پوشه">📂</button>
            </div>
          </div>
        </div>
      </div>
      <div class="detail-body">
        <div>
          <div class="stats-grid">
            <div class="stat-tile"><div class="stat-tile-label">${isGame ? "زمان بازی" : "زمان استفاده"}</div><div class="stat-tile-val">${fmtPlaytime(active.playtime_seconds)}</div></div>
            <div class="stat-tile"><div class="stat-tile-label">تعداد اجرا</div><div class="stat-tile-val">${toFa(active.launch_count || 0)} بار</div></div>
            <div class="stat-tile"><div class="stat-tile-label">آخرین اجرا</div><div class="stat-tile-val">${fmtDate(active.last_played)}</div></div>
          </div>
          <div class="detail-card">
            <h3>امتیاز${isGame ? " و وضعیت" : ""}</h3>
            <div class="stars" id="dp-stars" style="margin-bottom:${isGame ? "12px" : "0"}">${starsHtml}</div>
            ${isGame ? `<select id="dp-status" class="input">${Object.entries(STATUS_LABELS).map(([k, v]) => `<option value="${k}" ${active.status === k ? "selected" : ""}>${v}</option>`).join("")}</select>` : ""}
          </div>
        </div>
        <div>
          <div class="detail-card">
            <h3>مشخصات</h3>
            <div class="meta-list">
              ${active.genre ? `<div class="meta-row"><span>ژانر</span><strong>${esc(active.genre)}</strong></div>` : ""}
              ${active.developer ? `<div class="meta-row"><span>سازنده</span><strong>${esc(active.developer)}</strong></div>` : ""}
              <div class="meta-row"><span>منبع</span><strong>${esc(PLATFORM_LABELS[active.platform] || active.platform)}</strong></div>
              <div class="meta-row"><span>فایل</span><strong title="${esc(active.exe_path)}">${esc(active.exe_path ? active.exe_path.split(/[\\/]/).pop() : active.launch_uri || "—")}</strong></div>
            </div>
          </div>
          <button id="dp-delete" class="btn btn-danger" style="width:100%">🗑 حذف از لیست</button>
        </div>
      </div>
    `;
    layout.appendChild(listEl); layout.appendChild(panel);
    container.innerHTML = ""; container.appendChild(layout);

    // Restore exact list scroll position so clicking item #15 never jumps back to top!
    listEl.scrollTop = prevScroll;
    if (activeBtn) {
      const listRect = listEl.getBoundingClientRect();
      const btnRect = activeBtn.getBoundingClientRect();
      if (btnRect.top < listRect.top || btnRect.bottom > listRect.bottom) {
        activeBtn.scrollIntoView({ block: "nearest" });
      }
    }
    state.scrollPositions[detailKey] = listEl.scrollTop;
    panel.scrollTop = prevPanelScroll;

    panel.querySelector("#dp-play").addEventListener("click", () => togglePlayOrStopItem(active.id));
    panel.querySelector("#dp-edit").addEventListener("click", () => openEditModal(active));
    panel.querySelector("#dp-art-pick")?.addEventListener("click", () => openArtPickerModal(active));
    panel.querySelector("#dp-fps-design")?.addEventListener("click", () => openFpsDesignModal(active));
    panel.querySelector("#dp-save-bkp")?.addEventListener("click", () => handleSaveBackup(active));
    panel.querySelector("#dp-shortcut")?.addEventListener("click", async () => {
      const r = await api(`/api/items/${active.id}/shortcut`, { method: "POST" });
      if (r.ok) toast("شورتکات روی دسکتاپ ساخته شد 🔗", `${r.name} — با کلیک روش از داخل Midnight Launcher باز می‌شه!`);
      else toast("خطا در ساخت شورتکات", r.error || "", "error");
    });
    panel.querySelector("#dp-reveal").addEventListener("click", () => api(`/api/items/${active.id}/reveal`, { method: "POST" }));
    panel.querySelectorAll("#dp-stars .star").forEach((st) => st.addEventListener("click", () => updateItem(active.id, { rating: Number(st.dataset.rate) })));
    panel.querySelector("#dp-status")?.addEventListener("change", (e) => updateItem(active.id, { status: e.target.value }));
    panel.querySelector("#dp-delete").addEventListener("click", async () => {
      if (!confirm(`«${active.title}» از لیست حذف شود؟`)) return;
      await api(`/api/items/${active.id}`, { method: "DELETE" });
      state.items = state.items.filter((x) => x.id !== active.id);
      toast("حذف شد", active.title); renderAll();
    });
  }

  function renderGridView(list, container) {
    if (!state.scrollPositions) state.scrollPositions = {};
    const gridKey = `grid:${state.primaryTab}`;
    const existingGrid = container.querySelector(".grid-scroll");
    const prevGridScroll = existingGrid ? existingGrid.scrollTop : (state.scrollPositions[gridKey] || 0);
    const scroll = document.createElement("div"); scroll.className = "grid-scroll";
    scroll.addEventListener("scroll", () => { state.scrollPositions[gridKey] = scroll.scrollTop; }, { passive: true });
    const grid = document.createElement("div"); grid.className = "cards-grid";
    list.forEach((it) => {
      const running = isItemRunning(it.id);
      const card = document.createElement("div"); card.className = `poster-card ${running ? "is-running-card" : ""}`;
      card.innerHTML = `
        ${it.cover_url ? `<img class="poster-img" src="${it.cover_url}" alt="${esc(it.title)}" loading="lazy" decoding="async" />` : ""}
        <div class="poster-top-badges">
          <span class="mini-pill">${esc(PLATFORM_LABELS[it.platform] || it.category || "")}</span>
          ${running ? `<span class="mini-pill running-pill"><span class="running-dot"></span>در حال اجرا</span>` : ""}
        </div>
        <div class="poster-hover-play">
          <button class="circle-play ${running ? "is-running" : ""}" title="${running ? stopLabelFor(it) : "اجرا"}">${running ? "■" : "▶"}</button>
          <button class="circle-act" data-act="edit" title="ویرایش">✏️</button>
        </div>
        <div class="poster-overlay"><div class="poster-title">${esc(it.title)}</div><div class="poster-meta"><span>${it.playtime_seconds ? fmtPlaytime(it.playtime_seconds) : esc(it.category || "")}</span>${it.rating ? `<span>★ ${toFa(it.rating)}</span>` : ""}</div></div>
      `;
      card.addEventListener("mouseenter", () => { updateBackgroundFor(it); playSfx("move"); });
      card.addEventListener("click", (e) => {
        if (e.target.closest(".circle-play")) return togglePlayOrStopItem(it.id);
        if (e.target.closest('[data-act="edit"]')) return openEditModal(it);
        state.selectedId = it.id; state.view = "detail"; syncViewButtons(); renderAll();
      });
      grid.appendChild(card);
    });
    if (list[0]) updateBackgroundFor(list[0]);
    scroll.appendChild(grid); container.innerHTML = ""; container.appendChild(scroll);
    scroll.scrollTop = prevGridScroll;
  }

  function renderListView(list, container) {
    if (!state.scrollPositions) state.scrollPositions = {};
    const listKey = `list:${state.primaryTab}`;
    const existingWrap = container.querySelector(".list-wrap");
    const prevListScroll = existingWrap ? existingWrap.scrollTop : (state.scrollPositions[listKey] || 0);
    const wrap = document.createElement("div"); wrap.className = "list-wrap glass";
    wrap.addEventListener("scroll", () => { state.scrollPositions[listKey] = wrap.scrollTop; }, { passive: true });
    wrap.innerHTML = `<table class="data-table"><thead><tr><th>عنوان</th><th>منبع / دسته</th><th>زمان</th><th>اجرا</th><th>آخرین اجرا</th><th>امتیاز</th><th>عملیات</th></tr></thead><tbody></tbody></table>`;
    const tbody = wrap.querySelector("tbody");
    list.forEach((it) => {
      const running = isItemRunning(it.id);
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td><div class="table-title-cell">${it.icon_url || it.cover_url ? `<img src="${it.icon_url || it.cover_url}" alt="" />` : ""}<span>${esc(it.title)}</span>${running ? `<span class="mini-pill running-pill"><span class="running-dot"></span>فعال</span>` : ""}</div></td>
        <td><span class="mini-pill">${esc(it.kind === "game" ? PLATFORM_LABELS[it.platform] || it.platform : it.category || "سایر")}</span></td>
        <td>${fmtPlaytime(it.playtime_seconds)}</td><td>${toFa(it.launch_count || 0)}</td><td>${fmtDate(it.last_played)}</td><td>${it.rating ? "★ " + toFa(it.rating) : "—"}</td>
        <td><div class="table-actions-cell"><button class="btn ${running ? "btn-stop-sm" : "btn-primary"}" data-act="play" style="padding:5px 10px">${running ? "■ بستن" : "▶ اجرا"}</button><button class="btn btn-glass" data-act="edit" style="padding:5px 9px">✏️</button></div></td>
      `;
      tr.addEventListener("mouseenter", () => updateBackgroundFor(it));
      tr.querySelector('[data-act="play"]').addEventListener("click", () => togglePlayOrStopItem(it.id));
      tr.querySelector('[data-act="edit"]').addEventListener("click", () => openEditModal(it));
      tbody.appendChild(tr);
    });
    container.innerHTML = ""; container.appendChild(wrap);
    wrap.scrollTop = prevListScroll;
  }

  function renderEmpty(container) {
    const isL = state.primaryTab === "launchers", isS = state.primaryTab === "software";
    container.innerHTML = `
      <div class="empty-state glass">
        <div class="empty-icon">${isL ? "🚀" : isS ? "🧩" : "🎮"}</div>
        <h2>${isL ? "لانچری در لیست نیست" : isS ? "نرم‌افزاری اضافه نشده" : "بازی‌ای در این فیلتر نیست"}</h2>
        <p>${isL ? "لانچرها مدیریت دستی دارند." : isS ? "از «اسکن ویندوز» یا «افزودن» استفاده کن." : "از «اسکن بازی‌ها» یا «بازی‌های کرک‌شده» استفاده کن."}</p>
        <div style="display:flex; gap:10px; margin-top:6px;">
          ${!isL ? `<button class="btn btn-primary btn-lg" id="em-scan">${isS ? "اسکن ویندوز" : "اسکن بازی‌ها"}</button>` : ""}
          <button class="btn btn-glass btn-lg" id="em-add">+ افزودن دستی .exe</button>
        </div>
      </div>
    `;
    container.querySelector("#em-scan")?.addEventListener("click", triggerScan);
    container.querySelector("#em-add").addEventListener("click", openAddModal);
  }

  function syncViewButtons() { $$(".view-btn").forEach((b) => b.classList.toggle("active", b.dataset.view === state.view)); }

  function renderAll() {
    applyThemeSettings();
    renderPrimaryTabs();
    renderSidebar();
    syncViewButtons();
    const container = $("#content-area");
    if (state.primaryTab === "optimize") {
      updateHeading([]);
      renderOptimizePage(container);
      return;
    }
    const list = filteredItems();
    updateHeading(list);
    if (!list.length) return renderEmpty(container);
    if (state.view === "detail") renderDetailView(list, container);
    else if (state.view === "grid") renderGridView(list, container);
    else renderListView(list, container);
  }

  /* ===== Core Actions ===== */
  async function updateItem(id, patch) {
    const r = await api(`/api/items/${id}`, { method: "PUT", body: JSON.stringify(patch) });
    if (r.ok && r.item) { const idx = state.items.findIndex((x) => x.id === id); if (idx >= 0) state.items[idx] = r.item; renderAll(); }
    return r;
  }

  async function togglePlayOrStopItem(id) {
    if (isItemRunning(id)) return stopItemById(id);
    return launchItem(id);
  }

  async function stopItemById(id) {
    const it = state.items.find((x) => x.id === id);
    if (!it) return;
    playSfx("move"); rumble(0.25, 0.2, 120);
    const r = await api(`/api/items/${id}/stop`, { method: "POST" });
    if (!r.ok) return toast("خطا در بستن", r.error || "امکان بستن وجود نداشت.", "error");
    if (Array.isArray(r.running_ids)) syncRunningIdsFromList(r.running_ids);
    else state.runningIds.delete(Number(id));
    if (r.restored) {
      state.isBoosted = false;
      toast(`${it.title} بسته شد ✅`, `سیستم به حالت عادی بازگشت (${toFa(r.restored.restored_keys || 0)} تنظیم)`, "boost");
    } else {
      toast(`${it.title} بسته شد`, r.message || "", "success");
    }
    renderAll();
    if (state.fsOpen) renderFullscreen();
  }

  async function launchItem(id) {
    const it = state.items.find((x) => x.id === id);
    if (!it) return;
    playSfx("launch"); rumble(0.65, 0.4, 220);
    // Flip button immediately to "بستن بازی" so the user sees instant visual confirmation!
    state.runningIds.add(Number(id));
    renderAll();
    if (state.fsOpen) renderFullscreen();
    const r = await api(`/api/items/${id}/launch`, { method: "POST" });
    if (!r.ok) {
      state.runningIds.delete(Number(id));
      renderAll();
      if (state.fsOpen) renderFullscreen();
      return toast("خطا در اجرا", r.error || "امکان اجرا وجود نداشت.", "error");
    }
    if (Array.isArray(r.running_ids)) syncRunningIdsFromList(r.running_ids);
    if (r.item) { const idx = state.items.findIndex((x) => x.id === id); if (idx >= 0) state.items[idx] = r.item; }
    if (r.boost) {
      toast(`در حال اجرای ${it.title} 🚀`, `⚡ رم آزاد شد: ${toFa(r.boost.freed_mb)} MB • Power Plan گیمینگ فعال`, "boost");
      updateMiniRam({ total_mb: r.boost.total_mb, used_mb: r.boost.after_used_mb, avail_mb: r.boost.avail_mb, percent: r.boost.after_percent });
    } else toast(`در حال اجرای ${it.title}`, "دکمه به «بستن» تغییر کرد ✅", "success");
    renderAll();
    if (state.fsOpen) renderFullscreen();
  }

  async function refreshItems() {
    const r = await api("/api/items");
    if (r.ok) { state.items = r.items; renderAll(); }
  }

  async function triggerScan() {
    if (state.primaryTab === "software") return openSoftwareImportModal();
    if (state.primaryTab === "launchers") return;
    toast("در حال اسکن بازی‌ها...", "Steam، Epic، Ubisoft، EA و GOG (لانچرها اسکن نمی‌شوند)", "boost", 3000);
    const r = await api("/api/scan", { method: "POST", body: JSON.stringify({ fetch_online: true }) });
    if (r.ok) { await refreshItems(); toast("اسکن کامل شد ✅", `${toFa(r.added_games)} بازی جدید • ${toFa(r.updated)} بروزرسانی`); }
  }

  async function handleSaveBackup(item) {
    let sdir = item.save_dir || "";
    if (!sdir) {
      toast("پوشه سیو بازی را انتخاب کن", item.title, "boost", 3000);
      const pr = await api("/api/pick_file?kind=folder");
      if (!pr.path) return;
      sdir = pr.path;
    }
    const r = await api(`/api/items/${item.id}/backup_save`, { method: "POST", body: JSON.stringify({ save_dir: sdir }) });
    if (r.ok) {
      item.save_dir = sdir;
      toast("بکاپ سیو ذخیره شد 💾", `${toFa(r.files)} فایل (${toFa(r.size_kb)} KB)`);
    } else toast("خطا در بکاپ", r.error, "error");
  }

  /* ===== Modals ===== */
  function openModal(html, wide = false) {
    const box = $("#modal-box");
    box.className = `modal glass ${wide ? "modal-wide" : ""}`;
    box.innerHTML = html;
    $("#modal-backdrop").classList.remove("hidden");
    box.querySelectorAll("[data-close-modal]").forEach((el) => el.addEventListener("click", closeModal));
    return box;
  }
  function closeModal() {
    $("#modal-backdrop").classList.add("hidden");
    if (state.ctrlTimer) { cancelAnimationFrame(state.ctrlTimer); state.ctrlTimer = null; }
  }

  function applyCustomThemeVars() {
    const th = state.settings.theme || "winter";
    if (th === "custom") {
      const c1 = state.settings.custom_accent_1 || "#8b5cf6";
      const c2 = state.settings.custom_accent_2 || "#38bdf8";
      const bg = state.settings.custom_bg || "#1e1b4b";
      document.documentElement.style.setProperty("--accent", c1);
      document.documentElement.style.setProperty("--accent-2", c2);
      document.documentElement.style.setProperty("--accent-glow", c1 + "80");
      document.documentElement.style.setProperty("--custom-bg-1", bg);
    } else {
      document.documentElement.style.removeProperty("--accent");
      document.documentElement.style.removeProperty("--accent-2");
      document.documentElement.style.removeProperty("--accent-glow");
      document.documentElement.style.removeProperty("--custom-bg-1");
    }
  }

  function openThemeModal() {
    const cur = state.settings.theme || "winter";
    const c1 = state.settings.custom_accent_1 || "#8b5cf6";
    const c2 = state.settings.custom_accent_2 || "#38bdf8";
    const bg = state.settings.custom_bg || "#1e1b4b";
    const box = openModal(`
      <div class="modal-header"><h2>🎨 انتخاب و ساخت تم Midnight Launcher</h2><button class="icon-btn" data-close-modal>✕</button></div>
      <div class="theme-cards">
        ${THEMES.map((t) => `<div class="theme-card ${t.id === cur ? "active" : ""}" data-th="${t.id}"><div class="theme-swatch-circle" style="background:${t.swatch}"></div><div><div style="font-weight:800">${t.name}</div><div class="muted">${t.desc}</div></div></div>`).join("")}
      </div>
      <div class="detail-card" style="margin-top:14px;">
        <h3>🎨 تم‌ساز اختصاصی</h3>
        <div style="display:grid; grid-template-columns:repeat(3,1fr); gap:10px; align-items:center;">
          <label class="muted" style="display:flex; flex-direction:column; gap:5px; align-items:center;">رنگ اصلی<input type="color" id="ct-c1" value="${esc(c1)}" style="width:100%; height:36px; border:none; border-radius:8px; cursor:pointer;" /></label>
          <label class="muted" style="display:flex; flex-direction:column; gap:5px; align-items:center;">رنگ دوم<input type="color" id="ct-c2" value="${esc(c2)}" style="width:100%; height:36px; border:none; border-radius:8px; cursor:pointer;" /></label>
          <label class="muted" style="display:flex; flex-direction:column; gap:5px; align-items:center;">پس‌زمینه<input type="color" id="ct-bg" value="${esc(bg)}" style="width:100%; height:36px; border:none; border-radius:8px; cursor:pointer;" /></label>
        </div>
        <button id="ct-apply" class="btn btn-primary" style="width:100%; margin-top:10px;">اعمال تم سفارشی ✨</button>
      </div>
      <div style="margin-top:12px">
        <label class="toggle-row"><span>افکت ذرات / برف لایو پس‌زمینه ❄️</span><input type="checkbox" id="tm-snow" ${state.settings.snow_enabled !== false ? "checked" : ""} /></label>
      </div>
    `);
    box.querySelector("#ct-apply").addEventListener("click", async () => {
      const patch = {
        theme: "custom",
        custom_accent_1: box.querySelector("#ct-c1").value,
        custom_accent_2: box.querySelector("#ct-c2").value,
        custom_bg: box.querySelector("#ct-bg").value,
      };
      Object.assign(state.settings, patch);
      applyThemeSettings();
      applyCustomThemeVars();
      await api("/api/settings", { method: "POST", body: JSON.stringify(patch) });
      toast("تم سفارشی اعمال شد 🎨");
    });
    box.querySelectorAll("[data-th]").forEach((el) => {
      el.addEventListener("click", async () => {
        playSfx("confirm");
        const th = el.dataset.th;
        state.settings.theme = th;
        await api("/api/settings", { method: "POST", body: JSON.stringify({ theme: th }) });
        applyThemeSettings();
        box.querySelectorAll("[data-th]").forEach((x) => x.classList.toggle("active", x === el));
        toast("تم تغییر کرد ✨", THEMES.find((t) => t.id === th)?.name || th);
      });
    });
    box.querySelector("#tm-snow").addEventListener("change", async (e) => {
      state.settings.snow_enabled = e.target.checked;
      await api("/api/settings", { method: "POST", body: JSON.stringify({ snow_enabled: e.target.checked }) });
      applyThemeSettings();
    });
  }

  async function openCrackedScanModal() {
    const box = openModal(`
      <div class="modal-header"><h2>💿 اسکن بازی‌های کرک‌شده و بدون استور</h2><button class="icon-btn" data-close-modal>✕</button></div>
      <div style="display:flex; gap:8px; margin-bottom:10px;">
        <input id="cr-folder" class="input" value="${esc(state.settings.cracked_scan_folder || "D:\\Games")}" dir="ltr" />
        <button id="cr-browse" class="btn btn-glass">انتخاب پوشه</button>
        <button id="cr-go" class="btn btn-primary">اسکن</button>
      </div>
      <div id="cr-status" class="muted">در حال بررسی پوشه بازی‌ها...</div>
      <div id="cr-list" class="cand-list"></div>
      <div class="modal-footer">
        <button class="btn btn-glass" data-close-modal>بستن</button>
        <button id="cr-import" class="btn btn-primary">افزودن بازی‌های انتخاب‌شده</button>
      </div>
    `, true);
    let cands = [];
    const selected = new Set();
    const doScan = async (folder) => {
      box.querySelector("#cr-status").textContent = "در حال اسکن بازی‌ها...";
      const r = await api(`/api/cracked/candidates?folder=${encodeURIComponent(folder)}`);
      cands = r.candidates || [];
      selected.clear();
      box.querySelector("#cr-status").textContent = `${toFa(cands.length)} بازی مستقل/کرک‌شده در ${folder} پیدا شد`;
      const el = box.querySelector("#cr-list"); el.innerHTML = "";
      cands.forEach((c) => {
        const lbl = document.createElement("label");
        lbl.className = `cand-item ${c.already_added ? "added" : ""}`;
        lbl.innerHTML = `<input type="checkbox" ${c.already_added ? "disabled" : ""} /><div style="min-width:0;flex:1"><div style="font-weight:700">${esc(c.title)}</div><div class="muted" dir="ltr" style="text-align:right;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${esc(c.exe_path.split(/[\\/]/).pop())} ${c.already_added ? "• موجود" : ""}</div></div>`;
        lbl.querySelector("input").addEventListener("change", (e) => { if (e.target.checked) selected.add(c.exe_path); else selected.delete(c.exe_path); });
        el.appendChild(lbl);
      });
    };
    doScan(box.querySelector("#cr-folder").value);
    box.querySelector("#cr-browse").addEventListener("click", async () => {
      const pr = await api("/api/pick_file?kind=folder");
      if (pr.path) { box.querySelector("#cr-folder").value = pr.path; doScan(pr.path); }
    });
    box.querySelector("#cr-go").addEventListener("click", () => {
      const f = box.querySelector("#cr-folder").value.trim();
      state.settings.cracked_scan_folder = f;
      api("/api/settings", { method: "POST", body: JSON.stringify({ cracked_scan_folder: f }) });
      doScan(f);
    });
    box.querySelector("#cr-import").addEventListener("click", async () => {
      const chosen = cands.filter((c) => selected.has(c.exe_path));
      if (!chosen.length) return toast("موردی انتخاب نشده", "", "error");
      const ir = await api("/api/cracked/import", { method: "POST", body: JSON.stringify({ candidates: chosen }) });
      await refreshItems(); closeModal();
      toast("بازی‌ها اضافه شدند ✅", `${toFa(ir.added || 0)} بازی اضافه شد (دانلود خودکار بک‌گراند در حال انجام)`);
      setTimeout(refreshItems, 3500); setTimeout(refreshItems, 8000);
    });
  }

  function openFpsDesignModal(item = null) {
    const s = state.settings;
    let curCorner = s.overlay_corner || "top-left";
    let curColor = s.fps_color || "#22c55e";
    let curSize = Number(s.fps_size || 1);
    const bg = item?.hero_url || item?.cover_url || "";
    const presets = ["#22c55e", "#f8fafc", "#facc15", "#38bdf8", "#f43f5e", "#c084fc"];
    const posCss = (c) => {
      if (c === "top-right") return "top:12px; right:16px;";
      if (c === "bottom-left") return "bottom:12px; left:16px;";
      if (c === "bottom-right") return "bottom:12px; right:16px;";
      return "top:12px; left:16px;";
    };
    const sizePx = (sz) => (sz === 1 ? "18px" : sz === 2 ? "26px" : "34px");
    const box = openModal(`
      <div class="modal-header"><h2>🎯 تنظیم و پیش‌نمایش عدد FPS داخل بازی</h2><button class="icon-btn" data-close-modal>✕</button></div>
      <div id="fps-preview-stage" style="position:relative; width:100%; aspect-ratio:16/9; border-radius:14px; overflow:hidden; border:1px solid var(--border-strong); background:${bg ? `linear-gradient(rgba(4,8,18,.35),rgba(4,8,18,.55)), url('${bg}') center/cover` : "linear-gradient(135deg,#0f172a,#1e293b,#0b1120)"}; margin-bottom:14px;">
        <div id="fps-preview-num" style="position:absolute; ${posCss(curCorner)} color:${esc(curColor)}; font-family:Consolas,monospace; font-weight:900; font-size:${sizePx(curSize)}; text-shadow:0 2px 6px rgba(0,0,0,.95), 0 0 12px rgba(0,0,0,.85); line-height:1; direction:ltr;">120</div>
        <div style="position:absolute; inset:0; display:flex; align-items:center; justify-content:center; color:rgba(255,255,255,.28); font-weight:800; font-size:13px; pointer-events:none;">پیش‌نمایش صفحه‌ی بازی (فقط عدد FPS)</div>
      </div>
      <div class="form-grid">
        <div class="form-group">
          <label>مکان روی صفحه (کلید سریع: Shift+F9)</label>
          <div style="display:grid; grid-template-columns:1fr 1fr; gap:6px;">
            ${[["top-left", "↖ بالا-چپ"], ["top-right", "↗ بالا-راست"], ["bottom-left", "↙ پایین-چپ"], ["bottom-right", "↘ پایین-راست"]].map(([k, lbl]) => `<button class="btn ${curCorner === k ? "btn-primary" : "btn-glass"}" data-fp-corner="${k}">${lbl}</button>`).join("")}
          </div>
        </div>
        <div class="form-group">
          <label>اندازه‌ی عدد FPS</label>
          <div style="display:flex; gap:6px;">
            ${[[1, "کوچک (پیشنهادی)"], [2, "متوسط"], [3, "بزرگ"]].map(([sz, lbl]) => `<button class="btn ${curSize === sz ? "btn-primary" : "btn-glass"}" data-fp-size="${sz}" style="flex:1">${lbl}</button>`).join("")}
          </div>
        </div>
        <div class="form-group full">
          <label>رنگ عدد FPS</label>
          <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
            ${presets.map((c) => `<button type="button" data-fp-color="${c}" style="width:32px; height:32px; border-radius:50%; background:${c}; border:2px solid ${curColor.toLowerCase() === c ? "#fff" : "rgba(255,255,255,.25)"}; cursor:pointer;"></button>`).join("")}
            <input type="color" id="fp-color-picker" value="${esc(curColor)}" style="width:44px; height:32px; border:none; border-radius:8px; cursor:pointer; background:transparent;" />
          </div>
        </div>
      </div>
      <div class="modal-footer" style="justify-content:space-between;">
        <button class="btn btn-glass" id="fp-toggle-live">${state.system.overlay_running ? "■ خاموش کردن FPS" : "▶ روشن کردن FPS"}</button>
        <div style="display:flex; gap:8px;">
          <button class="btn btn-glass" data-close-modal>انصراف</button>
          <button class="btn btn-primary" id="fp-save">ذخیره و اعمال ✅</button>
        </div>
      </div>
    `);
    const updatePrev = () => {
      const num = box.querySelector("#fps-preview-num");
      num.style.top = ""; num.style.bottom = ""; num.style.left = ""; num.style.right = "";
      if (curCorner.includes("top")) num.style.top = "12px"; else num.style.bottom = "12px";
      if (curCorner.includes("left")) num.style.left = "16px"; else num.style.right = "16px";
      num.style.color = curColor;
      num.style.fontSize = sizePx(curSize);
    };
    box.querySelectorAll("[data-fp-corner]").forEach((b) => b.addEventListener("click", () => {
      curCorner = b.dataset.fpCorner;
      box.querySelectorAll("[data-fp-corner]").forEach((x) => { x.classList.toggle("btn-primary", x === b); x.classList.toggle("btn-glass", x !== b); });
      updatePrev();
    }));
    box.querySelectorAll("[data-fp-size]").forEach((b) => b.addEventListener("click", () => {
      curSize = Number(b.dataset.fpSize);
      box.querySelectorAll("[data-fp-size]").forEach((x) => { x.classList.toggle("btn-primary", x === b); x.classList.toggle("btn-glass", x !== b); });
      updatePrev();
    }));
    box.querySelectorAll("[data-fp-color]").forEach((b) => b.addEventListener("click", () => {
      curColor = b.dataset.fpColor;
      box.querySelector("#fp-color-picker").value = curColor;
      box.querySelectorAll("[data-fp-color]").forEach((x) => (x.style.borderColor = x === b ? "#fff" : "rgba(255,255,255,.25)"));
      updatePrev();
    }));
    box.querySelector("#fp-color-picker").addEventListener("input", (e) => {
      curColor = e.target.value;
      updatePrev();
    });
    box.querySelector("#fp-toggle-live").addEventListener("click", async () => {
      await toggleOverlay();
      box.querySelector("#fp-toggle-live").textContent = state.system.overlay_running ? "■ خاموش کردن FPS" : "▶ روشن کردن FPS";
    });
    box.querySelector("#fp-save").addEventListener("click", async () => {
      const r = await api("/api/system/fps_style", { method: "POST", body: JSON.stringify({ corner: curCorner, fps_color: curColor, fps_size: curSize }) });
      if (r.ok) {
        state.settings.overlay_corner = r.overlay_corner;
        state.settings.fps_color = r.fps_color;
        state.settings.fps_size = r.fps_size;
        toast("تنظیمات FPS ذخیره و روی RTSS اعمال شد ✅");
        closeModal();
      }
    });
  }

  async function openArtPickerModal(item) {
    const box = openModal(`
      <div class="modal-header"><h2>🖼 انتخاب کاور و بک‌گراند «${esc(item.title)}»</h2><button class="icon-btn" data-close-modal>✕</button></div>
      <div style="display:flex; gap:8px; margin-bottom:10px;">
        <input id="ap-q" class="input" value="${esc(item.title)}" autocomplete="off" spellcheck="false" dir="auto" />
        <button id="ap-clear" class="btn btn-glass" title="پاک کردن متن" style="padding:0 11px;">✕</button>
        <button id="ap-search" class="btn btn-primary">جستجو</button>
      </div>
      <div id="ap-body" class="muted">در حال دریافت پیشنهادها از Steam / SteamGridDB...</div>
    `, true);
    let loadToken = 0;
    const load = async (q) => {
      const myToken = ++loadToken;
      const bodyEl = box.querySelector("#ap-body");
      if (!bodyEl) return;
      bodyEl.textContent = "در حال جستجو...";
      const r = await api(`/api/items/${item.id}/search_art`, { method: "POST", body: JSON.stringify({ query: q }) });
      if (myToken !== loadToken || !box.isConnected) return;
      const covers = r.covers || [], heroes = r.heroes || [];
      if (!covers.length && !heroes.length) {
        bodyEl.textContent = "تصویری پیدا نشد. می‌توانی نام انگلیسی دقیق‌تر بازی را جستجو کنی.";
        return;
      }
      bodyEl.innerHTML = `
        <h4 style="margin:6px 0;color:#fff">کاورها (روی هرکدام کلیک کن تا انتخاب شود)</h4>
        <div class="art-gallery-grid">${covers.map((c) => `<div class="art-option" data-slot="cover" data-url="${esc(c.url)}"><img src="${esc(c.url)}" loading="lazy" /><div class="art-option-lbl">${esc(c.label)}</div></div>`).join("")}</div>
        <h4 style="margin:12px 0 6px;color:#fff">بک‌گراندها (Hero)</h4>
        <div class="art-gallery-grid">${heroes.map((h) => `<div class="art-option hero-opt" data-slot="hero" data-url="${esc(h.url)}"><img src="${esc(h.url)}" loading="lazy" /><div class="art-option-lbl">${esc(h.label)}</div></div>`).join("")}</div>
      `;
      box.querySelectorAll(".art-option").forEach((el) => {
        el.addEventListener("click", async () => {
          toast("در حال دانلود و اعمال تصویر...", "", "boost", 2200);
          const ar = await api(`/api/items/${item.id}/apply_art_url`, { method: "POST", body: JSON.stringify({ slot: el.dataset.slot, url: el.dataset.url }) });
          if (ar.ok && ar.item) {
            const idx = state.items.findIndex((x) => x.id === item.id);
            if (idx >= 0) state.items[idx] = ar.item;
            toast("تصویر انتخاب و ذخیره شد ✨");
            renderAll();
          } else toast("خطا", ar.error, "error");
        });
      });
    };
    const qInput = box.querySelector("#ap-q");
    qInput.addEventListener("keydown", (e) => {
      if (e.key === "Enter") { e.preventDefault(); load(qInput.value.trim()); }
    });
    box.querySelector("#ap-clear").addEventListener("click", () => {
      qInput.value = "";
      qInput.focus();
    });
    load(item.title);
    box.querySelector("#ap-search").addEventListener("click", () => load(qInput.value.trim()));
  }

  async function openStatsModal() {
    const r = await api("/api/stats");
    if (!r.ok) return;
    const maxPlay = Math.max(1, ...(r.top_games || []).map((g) => g.playtime_seconds || g.launch_count || 1));
    openModal(`
      <div class="modal-header"><h2>📊 آمار و خلاصه گیمینگ Midnight Launcher</h2><button class="icon-btn" data-close-modal>✕</button></div>
      <div class="kpi-grid">
        <div class="kpi-card"><div class="kpi-val">${toFa(r.total_games)}</div><div class="kpi-lbl">تعداد بازی‌ها</div></div>
        <div class="kpi-card"><div class="kpi-val">${fmtPlaytime(r.total_playtime_seconds)}</div><div class="kpi-lbl">مجموع زمان بازی</div></div>
        <div class="kpi-card"><div class="kpi-val">${toFa(r.total_launches)}</div><div class="kpi-lbl">مجموع اجراها</div></div>
        <div class="kpi-card"><div class="kpi-val">${toFa(r.total_ram_freed_mb)} MB</div><div class="kpi-lbl">رم آزادشده کل</div></div>
      </div>
      <div class="detail-card">
        <h3>پربازدیدترین بازی‌ها</h3>
        ${(r.top_games || []).map((g) => {
          const score = g.playtime_seconds || g.launch_count || 0;
          const pct = Math.max(6, Math.round((score * 100) / maxPlay));
          return `<div class="bar-row"><span style="white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${esc(g.title)}</span><div class="bar-track"><div class="bar-fill" style="width:${pct}%"></div></div><span class="muted">${g.playtime_seconds ? fmtPlaytime(g.playtime_seconds) : toFa(g.launch_count) + " بار"}</span></div>`;
        }).join("") || `<div class="muted">هنوز داده‌ای ثبت نشده</div>`}
      </div>
      <div class="detail-card">
        <h3>فضای خالی درایوها</h3>
        <div class="mini-table">${(r.drives || []).map((d) => `<div class="mini-row"><span>درایو ${esc(d.drive)}</span><span class="mb">${toFa(d.free_gb)} GB آزاد از ${toFa(d.total_gb)} GB</span></div>`).join("")}</div>
      </div>
    `, true);
  }

  async function openControllerModal() {
    const sys = await api("/api/system/status");
    const tools = sys.controller_tools || {};
    const prof = state.settings.controller_profile || "ps4";
    const box = openModal(`
      <div class="modal-header"><h2>🎮 مرکز کنترلر (PS4 / Xbox & DS4Windows)</h2><button class="icon-btn" data-close-modal>✕</button></div>
      <div class="detail-card">
        <h3>پروفایل نمایش دکمه‌ها و شبیه‌سازی</h3>
        <div style="display:flex; gap:10px; margin-bottom:10px;">
          <button class="btn ${prof === "ps4" ? "btn-primary" : "btn-glass"}" data-cp="ps4" style="flex:1">🎮 PS4 / DualShock (✕ ○ □ △)</button>
          <button class="btn ${prof === "xbox" ? "btn-primary" : "btn-glass"}" data-cp="xbox" style="flex:1">🟢 Xbox 360 / One (A B X Y)</button>
        </div>
        <div class="mini-row"><span>وضعیت DS4Windows</span><span class="mb">${tools.ds4windows_installed ? "نصب‌شده ✅" : "پیدا نشد"}</span></div>
        <div class="mini-row" style="margin-top:6px"><span>درایور مجازی ViGEmBus</span><span class="mb">${tools.vigem_installed ? "نصب‌شده ✅" : "نصب نیست"}</span></div>
        <div style="display:flex; gap:8px; margin-top:10px;">
          ${tools.ds4windows_installed ? `<button id="btn-launch-ds4" class="btn btn-primary" style="flex:1">اجرای DS4Windows (شبیه‌سازی کامل در بازی‌ها)</button>` : ""}
        </div>
        <label class="toggle-row" style="margin-top:8px"><span>اجرای خودکار DS4Windows قبل از شروع بازی</span><input type="checkbox" id="opt-auto-ds4" ${state.settings.auto_ds4windows ? "checked" : ""} /></label>
      </div>
      <div class="detail-card">
        <h3>تست زنده دسته و ویبره (Haptic Rumble)</h3>
        <div id="gp-live-name" class="muted">یک دکمه روی دسته فشار بده تا شناسایی شود...</div>
        <div class="ctrl-grid">
          <div style="text-align:center"><div class="muted">آنالوگ چپ</div><div class="stick-box"><div id="st-l" class="stick-dot"></div></div></div>
          <div style="text-align:center"><div class="muted">آنالوگ راست</div><div class="stick-box"><div id="st-r" class="stick-dot"></div></div></div>
        </div>
        <div id="gp-buttons" class="btn-chips"></div>
        <div style="display:flex; gap:8px; margin-top:12px;">
          <button id="btn-rumble-soft" class="btn btn-glass" style="flex:1">〰 تست ویبره ملایم</button>
          <button id="btn-rumble-strong" class="btn btn-primary" style="flex:1">💥 تست ویبره قوی</button>
        </div>
      </div>
    `, true);

    box.querySelectorAll("[data-cp]").forEach((b) => {
      b.addEventListener("click", async () => {
        playSfx("confirm");
        state.settings.controller_profile = b.dataset.cp;
        await api("/api/settings", { method: "POST", body: JSON.stringify({ controller_profile: b.dataset.cp }) });
        box.querySelectorAll("[data-cp]").forEach((x) => { x.className = `btn ${x === b ? "btn-primary" : "btn-glass"}`; });
        toast("پروفایل کنترلر تغییر کرد", b.dataset.cp.toUpperCase());
      });
    });
    box.querySelector("#btn-launch-ds4")?.addEventListener("click", async () => {
      const r = await api("/api/system/ds4windows", { method: "POST" });
      toast(r.ok ? "DS4Windows اجرا شد ✅" : "خطا", r.error || "شبیه‌سازی دسته فعال است", r.ok ? "success" : "error");
    });
    box.querySelector("#opt-auto-ds4").addEventListener("change", (e) => {
      state.settings.auto_ds4windows = e.target.checked;
      api("/api/settings", { method: "POST", body: JSON.stringify({ auto_ds4windows: e.target.checked }) });
    });
    box.querySelector("#btn-rumble-soft").addEventListener("click", () => { rumble(0.35, 0.5, 350); toast("ویبره ارسال شد"); });
    box.querySelector("#btn-rumble-strong").addEventListener("click", () => { rumble(1.0, 0.85, 550); toast("ویبره قوی ارسال شد 💥"); });

    const btnNames = () => (state.settings.controller_profile === "xbox" ? ["A", "B", "X", "Y", "LB", "RB", "LT", "RT", "View", "Menu", "L3", "R3", "↑", "↓", "←", "→"] : ["✕", "○", "□", "△", "L1", "R1", "L2", "R2", "Share", "Opt", "L3", "R3", "↑", "↓", "←", "→"]);
    const loop = () => {
      if ($("#modal-backdrop").classList.contains("hidden")) { state.ctrlTimer = null; return; }
      const gp = (navigator.getGamepads ? navigator.getGamepads() : []).find(Boolean);
      const nameEl = box.querySelector("#gp-live-name");
      if (gp && nameEl) {
        nameEl.textContent = `✅ متصل: ${gp.id}`;
        const lx = (gp.axes[0] || 0) * 32, ly = (gp.axes[1] || 0) * 32;
        const rx = (gp.axes[2] || 0) * 32, ry = (gp.axes[3] || 0) * 32;
        const sl = box.querySelector("#st-l"), sr = box.querySelector("#st-r");
        if (sl) sl.style.transform = `translate(calc(-50% + ${lx}px), calc(-50% + ${ly}px))`;
        if (sr) sr.style.transform = `translate(calc(-50% + ${rx}px), calc(-50% + ${ry}px))`;
        const labels = btnNames();
        const bWrap = box.querySelector("#gp-buttons");
        if (bWrap) bWrap.innerHTML = gp.buttons.slice(0, 16).map((b, i) => `<span class="gp-chip ${b.pressed ? "pressed" : ""}">${labels[i] || i}</span>`).join("");
      }
      state.ctrlTimer = requestAnimationFrame(loop);
    };
    state.ctrlTimer = requestAnimationFrame(loop);
  }

  function openAddCategoryModal(kind) {
    const key = kind === "game" ? "custom_game_categories" : "custom_categories";
    const box = openModal(`
      <div class="modal-header"><h2>🎄 افزودن دسته‌بندی ${kind === "game" ? "بازی" : "نرم‌افزار"}</h2><button class="icon-btn" data-close-modal>✕</button></div>
      <div class="form-group"><label>نام دسته‌بندی</label><input id="new-cat-name" class="input" placeholder="مثال: آنلاین، داستانی، طراحی..." /></div>
      <div class="modal-footer"><button class="btn btn-glass" data-close-modal>انصراف</button><button id="new-cat-save" class="btn btn-primary">افزودن</button></div>
    `);
    const inp = box.querySelector("#new-cat-name"); setTimeout(() => inp.focus(), 20);
    const submit = async () => {
      const name = inp.value.trim();
      if (!name) return;
      const custom = Array.isArray(state.settings[key]) ? state.settings[key].slice() : [];
      if (allCategoriesFor(kind).includes(name)) return toast("تکراری است", "", "error");
      custom.push(name); state.settings[key] = custom;
      await api("/api/settings", { method: "POST", body: JSON.stringify({ [key]: custom }) });
      closeModal(); state.filter = `cat:${name}`; toast("دسته‌بندی اضافه شد 🎄", name); renderAll();
    };
    box.querySelector("#new-cat-save").addEventListener("click", submit);
    inp.addEventListener("keydown", (e) => { if (e.key === "Enter") submit(); });
  }

  function openAddModal() {
    const defKind = state.primaryTab === "launchers" ? "launcher" : state.primaryTab === "software" ? "software" : "game";
    const box = openModal(`
      <div class="modal-header"><h2>➕ افزودن دستی فایل (.exe / .lnk)</h2><button class="icon-btn" data-close-modal>✕</button></div>
      <div class="form-grid">
        <div class="form-group full"><label>مسیر فایل</label><div class="input-with-btn"><input id="add-path" class="input" dir="ltr" /><button id="add-browse" class="btn btn-glass">انتخاب...</button></div></div>
        <div class="form-group"><label>عنوان</label><input id="add-title" class="input" /></div>
        <div class="form-group"><label>بخش</label><select id="add-kind" class="input"><option value="game" ${defKind === "game" ? "selected" : ""}>🎮 بازی‌ها</option><option value="launcher" ${defKind === "launcher" ? "selected" : ""}>🚀 لانچرها</option><option value="software" ${defKind === "software" ? "selected" : ""}>🧩 نرم‌افزارها</option></select></div>
        <div class="form-group full"><label>دسته‌بندی</label><select id="add-cat" class="input">${allCategoriesFor(defKind === "software" ? "software" : "game").map((c) => `<option value="${esc(c)}">${esc(c)}</option>`).join("")}</select></div>
      </div>
      <div class="modal-footer"><button class="btn btn-glass" data-close-modal>انصراف</button><button id="add-submit" class="btn btn-primary">افزودن</button></div>
    `);
    box.querySelector("#add-browse").addEventListener("click", async () => {
      const r = await api("/api/pick_file?kind=exe");
      if (r.path) { box.querySelector("#add-path").value = r.path; if (!box.querySelector("#add-title").value) box.querySelector("#add-title").value = r.path.split(/[\\/]/).pop().replace(/\.(exe|lnk)$/i, ""); }
    });
    box.querySelector("#add-submit").addEventListener("click", async () => {
      const path = box.querySelector("#add-path").value.trim();
      if (!path) return toast("مسیر خالی است", "", "error");
      const kind = box.querySelector("#add-kind").value;
      const r = await api("/api/items/add_from_path", { method: "POST", body: JSON.stringify({ path, title: box.querySelector("#add-title").value.trim(), kind, category: kind === "launcher" ? "لانچرها" : box.querySelector("#add-cat").value }) });
      if (!r.ok) return toast("خطا", r.error, "error");
      state.items.unshift(r.item); state.primaryTab = kind === "launcher" ? "launchers" : kind === "software" ? "software" : "games"; state.selectedId = r.item.id;
      closeModal();
      toast("اضافه شد ✅", kind === "game" ? `${r.item.title} — در حال دانلود خودکار بک‌گراند و کاور...` : r.item.title);
      renderAll();
      if (kind === "game") { setTimeout(refreshItems, 3000); setTimeout(refreshItems, 7000); }
    });
  }

  function openEditModal(item) {
    const box = openModal(`
      <div class="modal-header"><h2>✏️ ویرایش «${esc(item.title)}»</h2><button class="icon-btn" data-close-modal>✕</button></div>
      <div class="form-grid">
        <div class="form-group"><label>عنوان</label><input id="ed-title" class="input" value="${esc(item.title)}" /></div>
        <div class="form-group"><label>بخش</label><select id="ed-kind" class="input"><option value="game" ${item.kind === "game" ? "selected" : ""}>🎮 بازی‌ها</option><option value="launcher" ${item.kind === "launcher" ? "selected" : ""}>🚀 لانچرها</option><option value="software" ${item.kind === "software" ? "selected" : ""}>🧩 نرم‌افزارها</option></select></div>
        <div class="form-group full"><label>دسته‌بندی</label><select id="ed-cat" class="input">${allCategoriesFor(item.kind === "software" ? "software" : "game").map((c) => `<option value="${esc(c)}" ${item.category === c ? "selected" : ""}>${esc(c)}</option>`).join("")}</select></div>
        <div class="form-group full"><label>مسیر فایل (.exe)</label><div class="input-with-btn"><input id="ed-exe" class="input" value="${esc(item.exe_path)}" dir="ltr" /><button id="ed-browse-exe" class="btn btn-glass">انتخاب...</button></div></div>
        <div class="form-group full"><label>پوشه سیو بازی (برای Save Backup)</label><div class="input-with-btn"><input id="ed-save-dir" class="input" value="${esc(item.save_dir || "")}" dir="ltr" /><button id="ed-browse-save" class="btn btn-glass">انتخاب...</button></div></div>
        <div class="form-group"><label>آرگومان خط فرمان</label><input id="ed-args" class="input" value="${esc(item.launch_args)}" dir="ltr" /></div>
        <div class="form-group"><label>وضعیت</label><select id="ed-status" class="input">${Object.entries(STATUS_LABELS).map(([k, v]) => `<option value="${k}" ${item.status === k ? "selected" : ""}>${v}</option>`).join("")}</select></div>
        <div class="form-group full"><label class="toggle-row"><span>اجرا به عنوان Administrator${item.kind === "software" ? " (همیشگی برای نرم‌افزارها)" : ""}</span><input type="checkbox" id="ed-admin" ${(item.run_as_admin || item.kind === "software") ? "checked" : ""} ${item.kind === "software" ? "disabled" : ""} /></label></div>
        <div class="form-group full"><div class="art-picker-row">
          <div class="art-slot"><img id="pv-cover" src="${item.cover_url || ""}" /><button class="btn btn-glass" data-pick-art="cover">تغییر کاور</button></div>
          <div class="art-slot"><img id="pv-hero" src="${item.hero_url || ""}" /><button class="btn btn-glass" data-pick-art="hero">تغییر بک‌گراند</button></div>
          <div class="art-slot"><img id="pv-logo" src="${item.logo_url || ""}" /><button class="btn btn-glass" data-pick-art="logo">تغییر لوگو</button></div>
        </div></div>
      </div>
      <div class="modal-footer"><button class="btn btn-glass" data-close-modal>انصراف</button><button id="ed-save" class="btn btn-primary">ذخیره تغییرات</button></div>
    `, true);
    box.querySelector("#ed-browse-exe").addEventListener("click", async () => { const r = await api("/api/pick_file?kind=exe"); if (r.path) box.querySelector("#ed-exe").value = r.path; });
    box.querySelector("#ed-browse-save").addEventListener("click", async () => { const r = await api("/api/pick_file?kind=folder"); if (r.path) box.querySelector("#ed-save-dir").value = r.path; });
    box.querySelectorAll("[data-pick-art]").forEach((btn) => btn.addEventListener("click", async () => {
      const slot = btn.dataset.pickArt;
      const r = await api("/api/pick_file?kind=image"); if (!r.path) return;
      const up = await api(`/api/items/${item.id}/upload_art`, { method: "POST", body: JSON.stringify({ slot, path: r.path }) });
      if (up.ok && up.item) { const i = state.items.findIndex((x) => x.id === item.id); if (i >= 0) state.items[i] = up.item; box.querySelector(`#pv-${slot}`).src = up.item[`${slot}_url`]; renderAll(); }
    }));
    box.querySelector("#ed-save").addEventListener("click", async () => {
      await updateItem(item.id, {
        title: box.querySelector("#ed-title").value.trim() || item.title,
        kind: box.querySelector("#ed-kind").value,
        category: box.querySelector("#ed-cat").value,
        exe_path: box.querySelector("#ed-exe").value.trim(),
        save_dir: box.querySelector("#ed-save-dir").value.trim(),
        launch_args: box.querySelector("#ed-args").value.trim(),
        status: box.querySelector("#ed-status").value,
        run_as_admin: box.querySelector("#ed-kind").value === "software" ? true : box.querySelector("#ed-admin").checked,
      });
      closeModal(); toast("ذخیره شد ✅");
    });
  }

  async function openSoftwareImportModal() {
    const box = openModal(`
      <div class="modal-header"><h2>🔍 اسکن و انتخاب نرم‌افزارهای ویندوز</h2><button class="icon-btn" data-close-modal>✕</button></div>
      <div style="display:flex; gap:8px; margin-bottom:8px;"><input id="cand-search" class="input" placeholder="فیلتر..." /><button id="cand-select-all" class="btn btn-glass">انتخاب همه</button></div>
      <div id="cand-status" class="muted">در حال اسکن...</div><div id="cand-list" class="cand-list"></div>
      <div class="modal-footer"><button class="btn btn-glass" data-close-modal>بستن</button><button id="cand-import" class="btn btn-primary">افزودن موارد انتخاب‌شده</button></div>
    `, true);
    const r = await api("/api/software/candidates");
    const cands = r.candidates || []; const selected = new Set();
    const render = (f = "") => {
      const q = f.trim().toLowerCase();
      const filtered = cands.filter((c) => !q || `${c.title} ${c.category}`.toLowerCase().includes(q));
      box.querySelector("#cand-status").textContent = `${toFa(filtered.length)} نرم‌افزار پیدا شد`;
      const el = box.querySelector("#cand-list"); el.innerHTML = "";
      filtered.forEach((c) => {
        const lbl = document.createElement("label"); lbl.className = `cand-item ${c.already_added ? "added" : ""}`;
        lbl.innerHTML = `<input type="checkbox" ${selected.has(c.exe_path) ? "checked" : ""} ${c.already_added ? "disabled" : ""} /><div><div style="font-weight:700">${esc(c.title)}</div><div class="muted">${esc(c.category)}</div></div>`;
        lbl.querySelector("input").addEventListener("change", (e) => { if (e.target.checked) selected.add(c.exe_path); else selected.delete(c.exe_path); });
        el.appendChild(lbl);
      });
    };
    render();
    box.querySelector("#cand-search").addEventListener("input", (e) => render(e.target.value));
    box.querySelector("#cand-select-all").addEventListener("click", () => { cands.filter((c) => !c.already_added).forEach((c) => selected.add(c.exe_path)); render(box.querySelector("#cand-search").value); });
    box.querySelector("#cand-import").addEventListener("click", async () => {
      const chosen = cands.filter((c) => selected.has(c.exe_path));
      if (!chosen.length) return;
      const ir = await api("/api/software/import", { method: "POST", body: JSON.stringify({ candidates: chosen }) });
      await refreshItems(); state.primaryTab = "software"; closeModal(); toast("اضافه شد ✅", `${toFa(ir.added || 0)} نرم‌افزار`);
    });
  }

  /* ===== Razer Cortex-Grade Game Booster Page (بهینه سازی) ===== */
  async function fetchOptimizeData(rerender = false, force = false) {
    const r = await api("/api/optimize/status" + (force ? "?force=1" : ""));
    if (!r.ok) return;
    state.optData = r;
    state.isBoosted = !!r.is_boosted;
    state.system = { ...state.system, cpu: r.cpu, drives: r.drives, power: r.power, overlay_running: r.overlay_running, is_admin: r.is_admin };
    updateMiniRam(r.memory, r.cpu);
    if (rerender && state.primaryTab === "optimize") {
      renderOptimizePage($("#content-area"));
      renderSidebar();
      updateHeading([]);
    }
  }

  async function saveOptimizeSelections() {
    const payload = {
      cortex_close_exes: Array.from(state.optSelectedExes || []),
      cortex_stop_services: Array.from(state.optSelectedSvcs || []),
      cortex_stop_win_services: Array.from(state.optSelectedWinSvcs || []),
    };
    await api("/api/optimize/selections", { method: "POST", body: JSON.stringify(payload) });
  }

  function renderOptimizePage(container) {
    if (!state.optData) {
      container.innerHTML = `<div class="empty-state glass"><div class="empty-icon">⚡</div><h2>در حال آنالیز سیستم...</h2></div>`;
      fetchOptimizeData(true);
      return;
    }
    const d = state.optData;
    const mem = d.memory || state.wise.memory || {};
    const apps = d.kill_apps || [];
    const services = d.services || [];
    const winServices = d.windows_services || [];
    const tweaks = d.tweaks || [];
    const junk = d.junk || { total_mb: 0, total_files: 0, categories: [] };
    const logs = d.logs || [];
    const plans = d.power?.plans || [];
    const advPresets = d.power?.advanced_presets || [];
    const s = state.settings;
    const isB = !!state.isBoosted;
    const isAdm = !!d.is_admin;
    const cpuCores = Number(d.cpu_cores || 1);
    const affMode = d.cpu_affinity_mode || s.cpu_affinity_mode || "all";
    const last = d.last_boost;
    const curCorner = s.overlay_corner || "top-left";
    const curStyle = s.overlay_style || "full";
    const curOp = Number(s.overlay_opacity ?? 84);

    if (!state.optSubTab || !["specials", "processes", "services", "clean", "startup", "ping", "logs"].includes(state.optSubTab)) {
      state.optSubTab = "specials";
    }
    if (!state.optSelectedExes) {
      const savedExes = Array.isArray(d.saved_close_exes) ? d.saved_close_exes : null;
      state.optSelectedExes = new Set(savedExes !== null ? savedExes : apps.filter((a) => a.is_recommended).map((a) => a.exe));
    }
    if (!state.optSelectedSvcs) {
      state.optSelectedSvcs = new Set(Array.isArray(d.saved_stop_services) ? d.saved_stop_services : []);
    }
    if (!state.optSelectedWinSvcs) {
      state.optSelectedWinSvcs = new Set(Array.isArray(d.saved_stop_win_services) ? d.saved_stop_win_services : []);
    }

    const specials = tweaks.filter((t) => t.group === "specials");
    const explorer = tweaks.filter((t) => t.group === "explorer");
    const selectedTweaksCount = tweaks.filter((t) => t.enabled).length;

    const renderTweakCard = (t) => `
      <label class="tweak-card">
        <div>
          <div class="tweak-title">${esc(t.title)} ${t.applied_now ? `<span class="tweak-badge">فعال در سیستم</span>` : ""}</div>
          <div class="tweak-desc">${esc(t.desc)}</div>
        </div>
        <input type="checkbox" data-tw-id="${esc(t.id)}" ${t.enabled ? "checked" : ""} />
      </label>`;

    let panelHtml = "";
    if (state.optSubTab === "specials") {
      panelHtml = `
        <div class="cortex-panel glass">
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
            <div>
              <h3 style="font-size:15px; font-weight:800;">⚡ SPECIALS — بهینه‌سازی‌های ویژه ویندوز</h3>
              <p class="muted">تمام تغییرات قابل بازگردانی هستند و قبل از اعمال در boost_snapshot.json ذخیره می‌شوند.</p>
            </div>
            <button class="btn btn-glass" id="opt-refresh">↻ اسکن مجدد</button>
          </div>
          <div class="cortex-grid-2">${specials.map(renderTweakCard).join("")}</div>

          <h3 style="font-size:15px; font-weight:800; margin:18px 0 10px;">🖥 EXPLORER — بهینه‌سازی دسکتاپ و شبکه</h3>
          <div class="cortex-grid-2">${explorer.map(renderTweakCard).join("")}</div>

          <div class="cortex-grid-2" style="margin-top:16px;">
            <div class="detail-card" style="margin:0;">
              <h3>⚡ پاورپلن‌های گیمینگ فوق‌پیشرفته و ویندوز</h3>
              <div style="display:flex; flex-direction:column; gap:7px; margin-bottom:12px;">
                ${advPresets.map((pr) => `
                  <div style="display:flex; align-items:center; justify-content:space-between; gap:8px; padding:9px 11px; border-radius:11px; border:1px solid ${pr.is_active ? "rgba(52,211,153,.65)" : "var(--border)"}; background:${pr.is_active ? "rgba(16,185,129,.14)" : "rgba(255,255,255,.04)"};">
                    <div style="min-width:0;">
                      <div style="font-weight:800; font-size:12.5px;">${esc(pr.title)} <span class="group-tag" style="margin-right:4px;">${esc(pr.tag)}</span></div>
                      <div class="muted" style="font-size:10.5px;">${esc(pr.desc)}</div>
                    </div>
                    <button class="btn ${pr.is_active ? "btn-primary" : "btn-glass"}" data-pp-preset="${esc(pr.id)}" style="flex-shrink:0; padding:6px 10px; font-size:11.5px;">${pr.is_active ? "فعال ✅" : (pr.installed_guid ? "فعال‌سازی" : "ساخت و فعال")}</button>
                  </div>
                `).join("")}
              </div>
              <div style="border-top:1px solid rgba(255,255,255,.08); padding-top:10px; margin-bottom:12px;">
                <div class="muted" style="margin-bottom:6px;">تمام پاورپلن‌های نصب‌شده روی ویندوز:</div>
                <div style="display:flex; flex-direction:column; gap:6px;">
                  ${plans.map((p) => `<div style="display:flex; gap:6px;"><button class="btn ${p.active ? "btn-primary" : "btn-glass"}" data-pp="${esc(p.guid)}" style="flex:1; justify-content:space-between; padding:6px 10px;"><span>${esc(p.name)}</span><span>${p.active ? "فعال ✅" : "انتخاب"}</span></button>${p.is_custom ? `<button class="btn btn-glass" data-pp-del="${esc(p.guid)}" title="حذف پاورپلن سفارشی" style="padding:6px 9px;">🗑</button>` : ""}</div>`).join("")}
                </div>
              </div>
              <div style="border-top:1px solid rgba(255,255,255,.08); padding-top:10px;">
                <div class="muted" style="margin-bottom:6px;">مدیریت هسته‌های CPU برای بازی (${toFa(cpuCores)} هسته منطقی):</div>
                <div style="display:flex; gap:6px;">
                  <button class="btn ${affMode === "all" ? "btn-primary" : "btn-glass"}" data-aff="all" style="flex:1">همه هسته‌ها</button>
                  <button class="btn ${affMode === "skip_core0" ? "btn-primary" : "btn-glass"}" data-aff="skip_core0" style="flex:1" ${cpuCores < 4 ? "disabled" : ""}>آزادسازی Core 0</button>
                </div>
              </div>
            </div>
            <div class="detail-card" style="margin:0;">
              <h3>🖥 HUD / FPS Overlay (F9 / Shift+F9)</h3>
              <div style="display:grid; grid-template-columns:1fr 1fr; gap:6px; margin-bottom:8px;">
                ${[["top-left", "↖ بالا-چپ"], ["top-right", "↗ بالا-راست"], ["bottom-left", "↙ پایین-چپ"], ["bottom-right", "↘ پایین-راست"]].map(([k, lbl]) => `<button class="btn ${curCorner === k ? "btn-primary" : "btn-glass"}" data-ov-corner="${k}">${lbl}</button>`).join("")}
              </div>
              <div style="display:flex; gap:6px; margin-bottom:8px;">
                <button class="btn ${curStyle === "full" ? "btn-primary" : "btn-glass"}" data-ov-style="full" style="flex:1">حالت کامل</button>
                <button class="btn ${curStyle === "compact" ? "btn-primary" : "btn-glass"}" data-ov-style="compact" style="flex:1">حالت فشرده</button>
              </div>
              <label style="font-size:11.5px; color:var(--text-muted); display:flex; justify-content:space-between;"><span>شفافیت HUD</span><span id="ov-op-lbl">${toFa(curOp)}٪</span></label>
              <input id="ov-opacity" type="range" min="35" max="100" value="${curOp}" style="width:100%; accent-color:var(--accent); margin-top:4px;" />
              <label class="toggle-row" style="margin-top:8px; font-size:11.5px;"><span>نمایش خودکار عدد FPS واقعی هنگام اجرای بازی</span><input type="checkbox" id="opt-auto-ov" ${s.auto_overlay_on_play !== false ? "checked" : ""} /></label>
              <button class="btn btn-glass" id="opt-fps-design" style="width:100%; margin-top:8px;">🎯 تنظیم رنگ، اندازه و مکان FPS با پیش‌نمایش</button>
              <div style="margin-top:8px; padding-top:8px; border-top:1px solid rgba(255,255,255,.08); display:flex; align-items:center; justify-content:space-between; gap:8px; flex-wrap:wrap;">
                <span class="muted" style="font-size:11px;">${state.system?.controller_tools?.rtss_installed ? "✅ RTSS متصل (فعال در تمام بازی‌ها)" : "⚠ برای Fullscreen/DX12 نصب RTSS پیشنهاد می‌شود"}</span>
                ${!state.system?.controller_tools?.rtss_installed ? `<button class="btn btn-primary" id="opt-install-rtss" style="padding:5px 10px; font-size:11.5px;">⬇ نصب رسمی RTSS</button>` : ""}
              </div>
            </div>
          </div>
        </div>`;
    } else if (state.optSubTab === "processes") {
      const q = (state.optProcSearch || "").trim().toLowerCase();
      const shown = apps.filter((a) => !q || `${a.label} ${a.exe} ${a.group}`.toLowerCase().includes(q));
      panelHtml = `
        <div class="cortex-panel glass">
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px; gap:8px; flex-wrap:wrap;">
            <div>
              <h3 style="font-size:15px; font-weight:800;">🧩 PROCESSES — برنامه‌های پس‌زمینه</h3>
              <p class="muted">انتخاب‌شده: ${toFa(state.optSelectedExes.size)} برنامه • کلیک روی BOOST NOW آن‌ها را می‌بندد.</p>
            </div>
            <div style="display:flex; gap:6px; flex-wrap:wrap;">
              <input id="opt-proc-q" class="input" placeholder="جستجو..." value="${esc(state.optProcSearch || "")}" style="width:150px; padding:6px 10px;" />
              <button class="btn btn-glass" id="opt-sel-rec">پیشنهادی</button>
              <button class="btn btn-glass" id="opt-sel-all">همه</button>
              <button class="btn btn-glass" id="opt-sel-none">هیچ‌کدام</button>
              <button class="btn btn-glass" id="opt-refresh">↻</button>
            </div>
          </div>
          <div class="cortex-proc-list" id="opt-proc-list">
            ${shown.map((a) => `
              <label class="kill-row" style="padding:10px 12px;">
                <span style="display:flex; align-items:center; gap:8px; min-width:0;">
                  <input type="checkbox" value="${esc(a.exe)}" ${state.optSelectedExes.has(a.exe) ? "checked" : ""} />
                  <span style="overflow:hidden; text-overflow:ellipsis; white-space:nowrap; font-weight:700;">${esc(a.label)} ${a.count > 1 ? `<span class="muted">(${toFa(a.count)})</span>` : ""}</span>
                  <span class="group-tag">${esc(a.group || "")}</span>
                </span>
                <span class="mb">${toFa(a.mb)} MB</span>
              </label>
            `).join("") || `<div class="muted">برنامه پس‌زمینه سنگینی یافت نشد ✅</div>`}
          </div>
        </div>`;
    } else if (state.optSubTab === "services") {
      panelHtml = `
        <div class="cortex-panel glass">
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px; gap:8px; flex-wrap:wrap;">
            <div>
              <h3 style="font-size:15px; font-weight:800;">⚙ SERVICES — سرویس‌های ویندوزی و غیرویندوزی</h3>
              <p class="muted">انتخاب‌های شما ذخیره می‌شوند و در Auto-Boost هم اعمال می‌شوند. ${isAdm ? "دسترسی Administrator فعال است ✅" : "برای توقف سرویس‌های سیستمی، برنامه را با دسترسی Admin اجرا کنید."}</p>
            </div>
            <div style="display:flex; gap:6px; flex-wrap:wrap;">
              ${!isAdm ? `<button class="btn btn-primary" id="opt-restart-admin">🛡 اجرا با دسترسی Admin</button>` : `<span class="group-tag" style="color:#86efac; padding:6px 10px;">🛡 Admin فعال</span>`}
              <button class="btn btn-glass" id="opt-refresh">↻ اسکن سرویس‌ها</button>
            </div>
          </div>

          <h4 style="font-size:13.5px; font-weight:800; margin:6px 0 8px;">🪟 سرویس‌های امن ویندوزی (${toFa(winServices.length)})</h4>
          <div class="cortex-proc-list" id="opt-winsvc-list" style="margin-bottom:16px;">
            ${winServices.map((sv) => `
              <label class="svc-row">
                <span style="display:flex; align-items:center; gap:9px; min-width:0;">
                  <input type="checkbox" value="${esc(sv.name)}" ${state.optSelectedWinSvcs.has(sv.name) ? "checked" : ""} />
                  <div style="min-width:0;">
                    <div style="font-weight:700; font-size:12.5px;">${esc(sv.display_name)}</div>
                    <div class="muted" style="font-size:10.5px;">${esc(sv.desc || "")} <span dir="ltr">(${esc(sv.name)})</span></div>
                  </div>
                </span>
                <span class="group-tag" style="color:#fde68a;">Windows</span>
              </label>
            `).join("") || `<div class="muted">سرویس امن ویندوزیِ قابل توقفی در حال اجرا نیست.</div>`}
          </div>

          <h4 style="font-size:13.5px; font-weight:800; margin:6px 0 8px;">🧩 سرویس‌های غیرویندوزی (${toFa(services.length)})</h4>
          <div class="cortex-proc-list" id="opt-svc-list">
            ${services.map((sv) => `
              <label class="svc-row">
                <span style="display:flex; align-items:center; gap:9px; min-width:0;">
                  <input type="checkbox" value="${esc(sv.name)}" ${state.optSelectedSvcs.has(sv.name) ? "checked" : ""} />
                  <div style="min-width:0;">
                    <div style="font-weight:700; font-size:12.5px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">${esc(sv.display_name)}</div>
                    <div class="muted" style="font-size:10.5px;" dir="ltr">${esc(sv.name)} • ${esc(sv.start_mode)}</div>
                  </div>
                </span>
                <span class="group-tag" style="color:#86efac;">Running</span>
              </label>
            `).join("") || `<div class="muted">سرویس غیرویندوزی در حال اجرا یافت نشد.</div>`}
          </div>
        </div>`;
    } else if (state.optSubTab === "clean") {
      panelHtml = `
        <div class="cortex-panel glass">
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:14px; gap:10px; flex-wrap:wrap;">
            <div>
              <h3 style="font-size:15px; font-weight:800;">🧹 SYSTEM CLEAN — پاکسازی فایل‌های اضافی</h3>
              <p class="muted">مجموع کش و فایل‌های قابل پاکسازی: <strong>${toFa(junk.total_mb)} MB</strong> (${toFa(junk.total_files)} فایل)</p>
            </div>
            <div style="display:flex; gap:8px;">
              <button class="btn btn-glass" id="opt-clean-scan">↻ اسکن مجدد</button>
              <button class="btn btn-primary" id="opt-clean-now">🧹 پاکسازی فوری</button>
            </div>
          </div>
          <div class="cortex-grid-2" id="opt-clean-list">
            ${(junk.categories || []).map((c) => `
              <label class="clean-card">
                <span style="display:flex; align-items:center; gap:10px;">
                  <input type="checkbox" value="${esc(c.id)}" ${c.default ? "checked" : ""} />
                  <div>
                    <div class="tweak-title">${esc(c.title)}</div>
                    <div class="tweak-desc">${esc(c.desc)}</div>
                  </div>
                </span>
                <div style="text-align:left; flex-shrink:0;">
                  <div style="font-weight:800; color:#fde68a;">${toFa(c.mb)} MB</div>
                  <div class="muted" style="font-size:10.5px;">${toFa(c.files)} فایل</div>
                </div>
              </label>
            `).join("")}
          </div>
          <div class="detail-card" style="margin:14px 0 0;">
            <h3>فضای خالی درایوها</h3>
            <div class="mini-table">${(d.drives || []).map((dr) => `<div class="mini-row"><span>درایو ${esc(dr.drive)}</span><span class="mb">${toFa(dr.free_gb)} GB آزاد از ${toFa(dr.total_gb)} GB (${toFa(dr.used_percent)}٪ پر)</span></div>`).join("")}</div>
          </div>
        </div>`;
    } else if (state.optSubTab === "startup") {
      const su = d.startup_apps || [];
      panelHtml = `
        <div class="cortex-panel glass">
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
            <div>
              <h3 style="font-size:15px; font-weight:800;">🚀 STARTUP APPS — برنامه‌های استارتاپ ویندوز</h3>
              <p class="muted">با خاموش‌کردن برنامه‌های غیرضروری هنگام روشن‌شدن ویندوز، سرعت بوت سیستم بالا می‌رود (بدون حذف برنامه).</p>
            </div>
            <button class="btn btn-glass" id="opt-refresh">↻ اسکن</button>
          </div>
          <div class="cortex-proc-list" id="opt-startup-list">
            ${su.map((st) => `
              <label class="svc-row">
                <div style="min-width:0;">
                  <div style="font-weight:700; font-size:12.5px;">${esc(st.name)}</div>
                  <div class="muted" style="font-size:10.5px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;" dir="ltr">${esc(st.command)}</div>
                </div>
                <input type="checkbox" data-su-name="${esc(st.name)}" ${st.enabled ? "checked" : ""} />
              </label>
            `).join("") || `<div class="muted">برنامه‌ی استارتاپی در مسیر کاربر پیدا نشد.</div>`}
          </div>
        </div>`;
    } else if (state.optSubTab === "ping") {
      const pr = state.pingResults;
      panelHtml = `
        <div class="cortex-panel glass">
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
            <div>
              <h3 style="font-size:15px; font-weight:800;">🌐 PING CHECKER — تست پینگ و پکت‌لاس گیمینگ</h3>
              <p class="muted">تست واقعی پینگ به DNSهای گیمینگ، عمومی و سرور استیم قبل از شروع بازی آنلاین.</p>
            </div>
            <button class="btn btn-primary" id="opt-run-ping">⚡ شروع تست پینگ</button>
          </div>
          ${pr?.best ? `<div class="cortex-compare" style="margin-bottom:12px;"><span>🏆 سریع‌ترین پاسخ: <strong>${esc(pr.best.label)}</strong> (${esc(pr.best.host)})</span><span class="ping-good">${toFa(pr.best.avg_ms)} ms</span></div>` : ""}
          <div class="mini-table">
            ${(pr?.results || []).map((x) => `
              <div class="mini-row">
                <span><strong>${esc(x.label)}</strong> <span class="muted" dir="ltr">(${esc(x.host)}) • ${esc(x.desc)}</span></span>
                <span class="ping-${esc(x.status)}">${x.avg_ms !== null ? `${toFa(x.avg_ms)} ms` : "Timeout"} • Loss ${toFa(x.loss_pct)}٪</span>
              </div>
            `).join("") || `<div class="muted">برای بررسی پینگ، دکمه‌ی «شروع تست پینگ» را بزنید.</div>`}
          </div>
        </div>`;
    } else {
      panelHtml = `
        <div class="cortex-panel glass">
          <h3 style="font-size:15px; font-weight:800; margin-bottom:12px;">📊 HISTORY — تاریخچه نشست‌های بهینه‌سازی</h3>
          <div class="mini-logs">
            ${logs.map((l) => `<div class="mini-row"><span>${esc(l.trigger_source)} <span class="muted">${fmtTime(l.created_at)}</span></span><span class="mb" style="color:#86efac">+${toFa(l.freed_mb)} MB • ${toFa(l.processes_trimmed || 0)} پروسه</span></div>`).join("") || `<div class="muted">هنوز بهینه‌سازی ثبت نشده است.</div>`}
          </div>
        </div>`;
    }

    container.innerHTML = `
      <div class="opt-page">
        <div class="cortex-hero glass ${isB ? "boosted" : ""}">
          <button id="cortex-main-btn" class="cortex-orb-btn ${isB ? "restore" : ""}">
            <span class="cortex-orb-icon">${isB ? "↺" : "⚡"}</span>
            <span class="cortex-orb-title">${isB ? "RESTORE" : "BOOST NOW"}</span>
            <span class="cortex-orb-sub">${isB ? "بازگردانی کامل" : `${toFa(d.readiness_score || 0)}٪ آمادگی`}</span>
          </button>
          <div>
            <div class="cortex-head-row" style="flex-wrap:wrap;">
              <div>
                <h2 style="font-size:23px; font-weight:800;">بهینه سازی گیمینگ (Game Booster)</h2>
                <p class="muted">تنظیمات واقعی رجیستری با Snapshot/Restore + پروسه‌ها + سرویس‌ها + پاکسازی سیستم</p>
              </div>
              <div style="display:flex; gap:8px; align-items:center; flex-wrap:wrap;">
                <label class="cortex-autoboost-toggle"><input type="checkbox" id="opt-autoboost-top" ${s.auto_boost_on_play ? "checked" : ""} />Auto-Boost</label>
                ${!d.explorer_running ? `<button class="btn btn-primary" id="opt-restore-explorer">🖥 بازگردانی explorer.exe</button>` : ""}
                <span class="cortex-score-pill">آمادگی گیمینگ: ${toFa(d.readiness_score || 0)}٪</span>
                <span class="cortex-status-pill ${isB ? "active" : ""}">${isB ? "✅ BOOSTED" : "حالت عادی"}</span>
              </div>
            </div>
            <div class="cortex-kpis">
              <div class="cortex-kpi"><div class="cortex-kpi-val">${toFa(d.cpu || 0)}٪</div><div class="cortex-kpi-lbl">مصرف CPU</div></div>
              <div class="cortex-kpi"><div class="cortex-kpi-val">${toFa(mem.percent || 0)}٪ (${fmtRamGB(mem.used_mb)})</div><div class="cortex-kpi-lbl">رم مصرف‌شده از ${fmtRamGB(mem.total_mb)}</div></div>
              <div class="cortex-kpi">
                <div class="cortex-kpi-val">${d.gpu_monitor_enabled && d.gpu?.available ? `${toFa(d.gpu.temp)}°C • ${toFa(d.gpu.util)}٪` : (d.gpu_monitor_enabled ? "—" : "خاموش")}</div>
                <div class="cortex-kpi-lbl" style="display:flex; justify-content:center; gap:6px; align-items:center;">
                  <span>${d.gpu_monitor_enabled && d.gpu?.available ? `GPU VRAM ${toFa(Math.round(d.gpu.vram_used_mb / 1024 * 10) / 10)}G` : "مانیتور GPU"}</span>
                  <label class="gpu-toggle-pill" style="padding:1px 6px; font-size:10px;"><input type="checkbox" id="opt-gpu-toggle" ${d.gpu_monitor_enabled ? "checked" : ""} />${d.gpu_monitor_enabled ? "ON" : "OFF"}</label>
                </div>
              </div>
              <div class="cortex-kpi"><div class="cortex-kpi-val">${toFa(selectedTweaksCount)} / ${toFa(tweaks.length)}</div><div class="cortex-kpi-lbl">توییک‌های انتخاب‌شده</div></div>
            </div>
            ${last ? `<div class="cortex-compare"><span>📊 آخرین Boost: رم از ${toFa(last.before_percent)}٪ → ${toFa(last.after_percent)}٪ (${toFa(last.tweaks_count || 0)} بهینه‌سازی اعمال شد)</span><span style="color:#86efac;">+${toFa(last.freed_mb)} MB آزاد شد</span></div>` : ""}
          </div>
        </div>

        <div class="cortex-subtabs" style="flex-wrap:wrap;">
          <button class="cortex-subtab ${state.optSubTab === "specials" ? "active" : ""}" data-osub="specials">⚡ SPECIALS & EXPLORER</button>
          <button class="cortex-subtab ${state.optSubTab === "processes" ? "active" : ""}" data-osub="processes">🧩 PROCESSES (${toFa(apps.length)})</button>
          <button class="cortex-subtab ${state.optSubTab === "services" ? "active" : ""}" data-osub="services">⚙ SERVICES (${toFa(winServices.length + services.length)})</button>
          <button class="cortex-subtab ${state.optSubTab === "clean" ? "active" : ""}" data-osub="clean">🧹 CLEAN (${toFa(junk.total_mb)} MB)</button>
          <button class="cortex-subtab ${state.optSubTab === "startup" ? "active" : ""}" data-osub="startup">🚀 STARTUP</button>
          <button class="cortex-subtab ${state.optSubTab === "ping" ? "active" : ""}" data-osub="ping">🌐 PING</button>
          <button class="cortex-subtab ${state.optSubTab === "logs" ? "active" : ""}" data-osub="logs">📊 HISTORY</button>
        </div>

        ${panelHtml}
      </div>`;

    container.querySelectorAll("[data-osub]").forEach((b) => b.addEventListener("click", () => {
      playSfx("move"); state.optSubTab = b.dataset.osub; renderOptimizePage(container); renderSidebar();
    }));

    container.querySelector("#opt-gpu-toggle")?.addEventListener("change", async (e) => {
      const en = e.target.checked;
      state.settings.gpu_monitor_enabled = en;
      if (state.optData) state.optData.gpu_monitor_enabled = en;
      await api("/api/settings", { method: "POST", body: JSON.stringify({ gpu_monitor_enabled: en }) });
      toast(en ? "مانیتور دمای GPU روشن شد 🌡" : "مانیتور دمای GPU خاموش شد");
      fetchOptimizeData(true, false);
    });
    container.querySelectorAll("[data-su-name]").forEach((cb) => cb.addEventListener("change", async () => {
      const r = await api("/api/optimize/startup", { method: "POST", body: JSON.stringify({ name: cb.dataset.suName, enabled: cb.checked }) });
      if (r.ok && state.optData) { state.optData.startup_apps = r.startup_apps; toast(cb.checked ? `${cb.dataset.suName} در استارتاپ فعال شد` : `${cb.dataset.suName} غیرفعال شد`); }
    }));
    container.querySelector("#opt-run-ping")?.addEventListener("click", async () => {
      const btn = container.querySelector("#opt-run-ping");
      if (btn) { btn.disabled = true; btn.textContent = "در حال تست..."; }
      const pr = await api("/api/optimize/ping", { method: "POST", body: JSON.stringify({}) });
      state.pingResults = pr;
      renderOptimizePage(container);
    });
    container.querySelector("#opt-autoboost-top")?.addEventListener("change", async (e) => {
      state.settings.auto_boost_on_play = e.target.checked;
      state.settings.auto_boost_after_play = e.target.checked;
      await api("/api/settings", { method: "POST", body: JSON.stringify({ auto_boost_on_play: e.target.checked, auto_boost_after_play: e.target.checked }) });
      applyThemeSettings();
      toast(e.target.checked ? "Auto-Boost فعال شد ✅" : "Auto-Boost خاموش شد");
    });

    container.querySelector("#opt-restore-explorer")?.addEventListener("click", async () => {
      const rr = await api("/api/optimize/restart_explorer", { method: "POST", body: JSON.stringify({}) });
      toast(rr.ok ? "explorer.exe بازگردانی شد ✅" : "خطا در بازگردانی explorer.exe", "", rr.ok ? "boost" : "error");
      fetchOptimizeData(true, true);
    });
    container.querySelector("#opt-restart-admin")?.addEventListener("click", async () => {
      const rr = await api("/api/system/restart_admin", { method: "POST", body: JSON.stringify({}) });
      if (rr.ok) toast("در حال راه‌اندازی مجدد با دسترسی Administrator...", "پنجره UAC ویندوز را تایید کنید", "boost", 4000);
      else toast("خطا در دریافت دسترسی Admin", rr.error || "", "error");
    });
    container.querySelector("#cortex-main-btn").addEventListener("click", async () => {
      if (state.isBoosted) {
        const rr = await api("/api/optimize/restore", { method: "POST", body: JSON.stringify({}) });
        state.isBoosted = false;
        if (rr.status) state.optData = rr.status;
        const rParts = [`${toFa(rr.restored_keys || 0)} تنظیم بازیابی شد`];
        if (rr.power_restored) rParts.push("پاورپلن برگشت");
        if (rr.explorer_restored) rParts.push("explorer.exe بازگردانی شد");
        if (rr.restored_services?.length) rParts.push(`${toFa(rr.restored_services.length)} سرویس شروع شد`);
        toast("سیستم به حالت اولیه بازگردانی شد ✅", rParts.join(" • "));
        renderOptimizePage(container); renderSidebar(); updateHeading([]);
      } else {
        await saveOptimizeSelections();
        await runQuickBoost(Array.from(state.optSelectedExes), Array.from(state.optSelectedSvcs), Array.from(state.optSelectedWinSvcs));
        await fetchOptimizeData(true);
      }
    });

    // Tweak checkboxes
    container.querySelectorAll("[data-tw-id]").forEach((cb) => cb.addEventListener("change", async () => {
      const tid = cb.dataset.twId;
      const r = await api("/api/optimize/tweak", { method: "POST", body: JSON.stringify({ id: tid, enabled: cb.checked }) });
      if (r.ok) state.settings.cortex_tweaks = r.cortex_tweaks;
      const tw = (state.optData?.tweaks || []).find((x) => x.id === tid);
      if (tw) tw.enabled = cb.checked;
    }));

    // Process checklist events
    container.querySelector("#opt-proc-q")?.addEventListener("input", (e) => {
      state.optProcSearch = e.target.value;
      renderOptimizePage(container);
      const inp = container.querySelector("#opt-proc-q");
      if (inp) { inp.focus(); inp.setSelectionRange(inp.value.length, inp.value.length); }
    });
    container.querySelectorAll("#opt-proc-list input").forEach((cb) => cb.addEventListener("change", () => {
      if (cb.checked) state.optSelectedExes.add(cb.value); else state.optSelectedExes.delete(cb.value);
      saveOptimizeSelections();
    }));
    container.querySelector("#opt-sel-rec")?.addEventListener("click", () => {
      state.optSelectedExes = new Set(apps.filter((a) => a.is_recommended).map((a) => a.exe));
      saveOptimizeSelections();
      renderOptimizePage(container);
    });
    container.querySelector("#opt-sel-all")?.addEventListener("click", () => {
      state.optSelectedExes = new Set(apps.map((a) => a.exe));
      saveOptimizeSelections();
      renderOptimizePage(container);
    });
    container.querySelector("#opt-sel-none")?.addEventListener("click", () => {
      state.optSelectedExes.clear();
      saveOptimizeSelections();
      renderOptimizePage(container);
    });

    // Services checklist events (persisted for Auto-Boost too!)
    container.querySelectorAll("#opt-winsvc-list input").forEach((cb) => cb.addEventListener("change", () => {
      if (cb.checked) state.optSelectedWinSvcs.add(cb.value); else state.optSelectedWinSvcs.delete(cb.value);
      saveOptimizeSelections();
    }));
    container.querySelectorAll("#opt-svc-list input").forEach((cb) => cb.addEventListener("change", () => {
      if (cb.checked) state.optSelectedSvcs.add(cb.value); else state.optSelectedSvcs.delete(cb.value);
      saveOptimizeSelections();
    }));

    // System Clean events
    container.querySelector("#opt-clean-scan")?.addEventListener("click", () => fetchOptimizeData(true));
    container.querySelector("#opt-clean-now")?.addEventListener("click", async () => {
      const cats = Array.from(container.querySelectorAll("#opt-clean-list input:checked")).map((i) => i.value);
      if (!cats.length) return toast("دسته‌ای انتخاب نشده", "", "error");
      const cr = await api("/api/optimize/clean", { method: "POST", body: JSON.stringify({ categories: cats }) });
      if (cr.ok) {
        if (cr.remaining) state.optData.junk = cr.remaining;
        toast("پاکسازی کامل شد 🧹", `${toFa(cr.cleaned_mb)} MB آزاد شد (${toFa(cr.removed_files)} فایل)`, "boost");
        renderOptimizePage(container);
      }
    });

    container.querySelector("#opt-refresh")?.addEventListener("click", () => fetchOptimizeData(true, true));
    container.querySelectorAll("[data-aff]").forEach((b) => b.addEventListener("click", async () => {
      const mode = b.dataset.aff;
      state.settings.cpu_affinity_mode = mode;
      if (state.optData) state.optData.cpu_affinity_mode = mode;
      await api("/api/optimize/selections", { method: "POST", body: JSON.stringify({ cpu_affinity_mode: mode }) });
      toast(mode === "skip_core0" ? "Core 0 برای ویندوز آزاد شد ⚡" : "همه هسته‌های CPU فعال شد");
      renderOptimizePage(container);
    }));
    container.querySelectorAll("[data-pp]").forEach((b) => b.addEventListener("click", async () => {
      await api("/api/system/power", { method: "POST", body: JSON.stringify({ guid: b.dataset.pp }) });
      toast("پاورپلن تغییر کرد ⚡"); fetchOptimizeData(true);
    }));
    container.querySelectorAll("[data-pp-preset]").forEach((b) => b.addEventListener("click", async () => {
      b.disabled = true; b.textContent = "در حال اعمال...";
      const r = await api("/api/system/power/preset", { method: "POST", body: JSON.stringify({ id: b.dataset.ppPreset }) });
      if (r.ok) toast(`${r.name} فعال شد ⚡`, `${toFa(r.applied_settings || 0)} پارامتر پیشرفته powercfg تنظیم شد`, "boost");
      else toast("خطا در ساخت/فعال‌سازی پاورپلن", r.error || "", "error");
      fetchOptimizeData(true);
    }));
    container.querySelectorAll("[data-pp-del]").forEach((b) => b.addEventListener("click", async () => {
      const r = await api("/api/system/power/delete", { method: "POST", body: JSON.stringify({ guid: b.dataset.ppDel }) });
      if (r.ok) toast("پاورپلن حذف شد");
      else toast("خطا در حذف", r.error || "", "error");
      fetchOptimizeData(true);
    }));
    container.querySelectorAll("[data-ov-corner]").forEach((b) => b.addEventListener("click", async () => {
      state.settings.overlay_corner = b.dataset.ovCorner;
      const r = await api("/api/system/overlay", { method: "POST", body: JSON.stringify({ enable: true, corner: b.dataset.ovCorner, restart: true }) });
      state.system.overlay_running = !!r.running;
      $("#btn-overlay")?.classList.toggle("active-toggle", state.system.overlay_running);
      toast("موقعیت HUD تغییر کرد 🖥", b.textContent.trim());
      renderOptimizePage(container);
    }));
    container.querySelectorAll("[data-ov-style]").forEach((b) => b.addEventListener("click", async () => {
      state.settings.overlay_style = b.dataset.ovStyle;
      const r = await api("/api/system/overlay", { method: "POST", body: JSON.stringify({ enable: true, style: b.dataset.ovStyle, restart: true }) });
      state.system.overlay_running = !!r.running;
      $("#btn-overlay")?.classList.toggle("active-toggle", state.system.overlay_running);
      renderOptimizePage(container);
    }));
    container.querySelector("#opt-fps-design")?.addEventListener("click", () => openFpsDesignModal(null));
    container.querySelector("#opt-install-rtss")?.addEventListener("click", async () => {
      const btn = container.querySelector("#opt-install-rtss");
      if (btn) { btn.disabled = true; btn.textContent = "در حال دانلود RTSS..."; }
      toast("در حال دانلود رسمی RTSS 7.3.7...", "فایل با SHA256 تایید می‌شود", "boost", 4000);
      const r = await api("/api/system/install_rtss", { method: "POST", body: JSON.stringify({}) });
      toast(r.ok ? "RTSS آماده نصب ✅" : "خطا در نصب RTSS", r.message || r.error || "", r.ok ? "boost" : "error", 6000);
      if (btn) { btn.disabled = false; btn.textContent = "⬇ نصب رسمی RTSS"; }
    });
    container.querySelector("#opt-auto-ov")?.addEventListener("change", async (e) => {
      state.settings.auto_overlay_on_play = e.target.checked;
      await api("/api/settings", { method: "POST", body: JSON.stringify({ auto_overlay_on_play: e.target.checked }) });
      toast(e.target.checked ? "نمایش خودکار FPS داخل بازی فعال شد ✅" : "نمایش خودکار FPS خاموش شد");
    });
    container.querySelector("#ov-opacity")?.addEventListener("change", async (e) => {
      const opacity = Number(e.target.value);
      state.settings.overlay_opacity = opacity;
      const lbl = container.querySelector("#ov-op-lbl");
      if (lbl) lbl.textContent = `${toFa(opacity)}٪`;
      if (state.system.overlay_running) await api("/api/system/overlay", { method: "POST", body: JSON.stringify({ enable: true, opacity, restart: true }) });
      else await api("/api/settings", { method: "POST", body: JSON.stringify({ overlay_opacity: opacity }) });
    });
  }

  async function runQuickBoost(closeExes = null, stopServices = null, stopWinServices = null) {
    playSfx("boost"); rumble(0.35, 0.25, 180);
    toast("در حال اجرای Game Booster...", "اعمال توییک‌ها، آزادسازی رم و ذخیره Snapshot بازگردانی", "boost", 2200);
    const payload = { trigger_source: "Game Booster دستی" };
    if (Array.isArray(closeExes)) payload.close_exes = closeExes;
    if (Array.isArray(stopServices)) payload.stop_services = stopServices;
    if (Array.isArray(stopWinServices)) payload.stop_win_services = stopWinServices;
    const r = await api("/api/optimize/boost", { method: "POST", body: JSON.stringify(payload) });
    if (r.ok) {
      state.isBoosted = true;
      if (r.status) state.optData = r.status;
      updateMiniRam({ total_mb: r.total_mb, used_mb: r.after_used_mb, avail_mb: r.avail_mb, percent: r.after_percent });
      const parts = [`${toFa(r.freed_mb)} MB رم آزاد شد`, `${toFa(r.tweaks_count || 0)} بهینه‌سازی اعمال شد`];
      if (r.closed_apps) parts.push(`${toFa(r.closed_apps)} برنامه بسته شد`);
      if (r.stopped_services?.length) parts.push(`${toFa(r.stopped_services.length)} سرویس متوقف شد`);
      if (r.explorer_closed) parts.push("explorer.exe موقتاً بسته شد");
      if (r.service_admin_required) parts.push(`${toFa(r.service_admin_required)} سرویس نیازمند Admin بود`);
      toast("BOOST COMPLETE ⚡", parts.join(" • "), "boost", 5800);
    }
  }

  /* ===== Post-Game Summary Modal ===== */
  function openPostGameSummaryModal(sum) {
    if (!sum) return;
    const mins = Math.max(1, Math.round((sum.duration_sec || 0) / 60));
    const fpsBlock = sum.fps_avg ? `<div class="summary-kpi"><div class="summary-kpi-val" style="color:#34d399">${toFa(sum.fps_avg)}</div><div class="summary-kpi-lbl">میانگین FPS${sum.fps_low1 ? ` (1%L: ${toFa(sum.fps_low1)})` : ""}</div></div>` : `<div class="summary-kpi"><div class="summary-kpi-val">${toFa(mins)} دقیقه</div><div class="summary-kpi-lbl">مدت جلسه بازی</div></div>`;
    openModal(`
      <div class="modal-header"><h2>📊 گزارش بعد از بازی — ${esc(sum.title)}</h2><button class="icon-btn" data-close-modal>✕</button></div>
      <p class="muted">${sum.external ? "👁 این بازی به‌صورت خودکار (Global Watcher) شناسایی شد." : "جلسه از داخل Midnight Launcher اجرا و ثبت شد."}</p>
      <div class="summary-kpis">
        ${fpsBlock}
        <div class="summary-kpi"><div class="summary-kpi-val">${toFa(sum.avg_cpu || 0)}٪ / ${toFa(sum.peak_cpu || 0)}٪</div><div class="summary-kpi-lbl">CPU میانگین / اوج</div></div>
        <div class="summary-kpi"><div class="summary-kpi-val">${toFa(sum.peak_ram_pct || 0)}٪</div><div class="summary-kpi-lbl">اوج مصرف رم</div></div>
      </div>
      <div class="cortex-compare">
        <span>⏱ مدت زمان: ${toFa(mins)} دقیقه ${sum.restored_keys ? `• ${toFa(sum.restored_keys)} تنظیم ویندوز بازیابی شد` : ""}</span>
        ${sum.ram_freed_mb ? `<span style="color:#86efac">+${toFa(sum.ram_freed_mb)} MB رم آزاد شده بود</span>` : ""}
      </div>
      <div class="modal-footer"><button class="btn btn-primary" data-close-modal>عالی!</button></div>
    `);
  }

  /* ===== Settings Modal ===== */
  function openSettingsModal() {
    const s = state.settings;
    const box = openModal(`
      <div class="modal-header"><h2>⚙️ تنظیمات Midnight Launcher (v${toFa(state.version)})</h2><button class="icon-btn" data-close-modal>✕</button></div>
      <div class="form-grid">
        <div class="form-group"><label>Language / زبان</label><select id="st-lang" class="glass-select" style="width:100%"><option value="fa" ${(s.language || "fa") === "fa" ? "selected" : ""}>فارسی (RTL)</option><option value="en" ${s.language === "en" ? "selected" : ""}>English (LTR)</option></select></div>
        <div class="form-group"><label>میزان Blur پس‌زمینه: <span id="lbl-blur">${toFa(s.bg_blur ?? 14)}px</span></label><input id="st-blur" type="range" min="0" max="36" value="${s.bg_blur ?? 14}" /></div>
        <div class="form-group"><label>شفافیت پس‌زمینه: <span id="lbl-op">${toFa(s.bg_opacity ?? 42)}٪</span></label><input id="st-op" type="range" min="5" max="85" value="${s.bg_opacity ?? 42}" /></div>
        <div class="form-group full"><label>کلید API رایگان SteamGridDB (اختیاری)</label><input id="st-sgdb" class="input" value="${esc(s.steamgriddb_api_key || "")}" dir="ltr" /></div>
        <div class="form-group full">
          <label class="toggle-row"><span>مانیتور دمای GPU (nvidia-smi) در HUD و بهینه‌سازی 🌡</span><input type="checkbox" id="st-gpu" ${s.gpu_monitor_enabled !== false ? "checked" : ""} /></label>
          <label class="toggle-row"><span>تشخیص خودکار بازی‌های بیرون لانچر (Global Game Watcher) 👁</span><input type="checkbox" id="st-watcher" ${s.global_game_watcher !== false ? "checked" : ""} /></label>
          <label class="toggle-row"><span>نمایش خودکار FPS واقعی هنگام اجرای بازی (PresentMon / RTSS)</span><input type="checkbox" id="st-auto-ov" ${s.auto_overlay_on_play !== false ? "checked" : ""} /></label>
          <label class="toggle-row"><span>بهینه‌سازی خودکار رم قبل از شروع بازی</span><input type="checkbox" id="st-bb" ${s.auto_boost_on_play ? "checked" : ""} /></label>
          <label class="toggle-row"><span>آزادسازی خودکار رم بعد از بستن بازی</span><input type="checkbox" id="st-ba" ${s.auto_boost_after_play ? "checked" : ""} /></label>
          <label class="toggle-row"><span>تغییر خودکار Power Plan به حالت گیمینگ (TUF Xtreme)</span><input type="checkbox" id="st-pp" ${s.auto_power_plan !== false ? "checked" : ""} /></label>
          <label class="toggle-row"><span>صداهای رابط کاربری (مثل PS5)</span><input type="checkbox" id="st-sfx" ${s.sfx_enabled !== false ? "checked" : ""} /></label>
          <label class="toggle-row"><span>افکت ذرات / برف پس‌زمینه ❄️</span><input type="checkbox" id="st-snow" ${s.snow_enabled !== false ? "checked" : ""} /></label>
          <label class="toggle-row"><span>شروع خودکار همراه با ویندوز</span><input type="checkbox" id="st-startup" ${s.auto_start ? "checked" : ""} /></label>
        </div>
        <div class="form-group full">
          <label>🔄 آپدیت و پشتیبان‌گیری</label>
          <input id="st-update-url" class="input" value="${esc(s.update_manifest_url || "")}" placeholder="آدرس update_manifest.json (اختیاری)" dir="ltr" style="margin-bottom:7px" />
          <div style="display:flex; gap:8px; flex-wrap:wrap;">
            <button id="st-check-update" class="btn btn-glass">🔎 بررسی آپدیت</button>
            <button id="st-apply-local-update" class="btn btn-glass">📦 آپدیت محلی</button>
            <button id="st-export" class="btn btn-glass">⬇ Backup JSON</button>
          </div>
          <div id="st-update-status" class="muted" style="margin-top:4px;"></div>
        </div>
      </div>
      <div class="modal-footer"><button class="btn btn-glass" data-close-modal>انصراف</button><button id="st-save" class="btn btn-primary">ذخیره تنظیمات</button></div>
    `, true);
    box.querySelector("#st-blur").addEventListener("input", (e) => (box.querySelector("#lbl-blur").textContent = `${toFa(e.target.value)}px`));
    box.querySelector("#st-op").addEventListener("input", (e) => (box.querySelector("#lbl-op").textContent = `${toFa(e.target.value)}٪`));
    box.querySelector("#st-export").addEventListener("click", async () => {
      const a = document.createElement("a");
      a.href = URL.createObjectURL(new Blob([JSON.stringify(await api("/api/backup/export"), null, 2)], { type: "application/json" }));
      a.download = "Midnight_Launcher_backup.json"; a.click();
    });
    box.querySelector("#st-check-update").addEventListener("click", async () => {
      const r = await api("/api/update/check", { method: "POST", body: JSON.stringify({ manifest_url: box.querySelector("#st-update-url").value.trim() }) });
      box.querySelector("#st-update-status").textContent = r.ok ? "✅ " + r.message : "❌ " + r.error;
    });
    box.querySelector("#st-apply-local-update").addEventListener("click", async () => {
      const picked = await openInAppPicker("update", "");
      if (!picked) return;
      const r = await api("/api/update/apply_local", { method: "POST", body: JSON.stringify({ path: picked }) });
      box.querySelector("#st-update-status").textContent = r.ok ? "✅ " + r.message : "❌ " + r.error;
    });
    box.querySelector("#st-save").addEventListener("click", async () => {
      const patch = {
        language: box.querySelector("#st-lang").value === "en" ? "en" : "fa",
        bg_blur: Number(box.querySelector("#st-blur").value),
        bg_opacity: Number(box.querySelector("#st-op").value),
        steamgriddb_api_key: box.querySelector("#st-sgdb").value.trim(),
        gpu_monitor_enabled: box.querySelector("#st-gpu").checked,
        global_game_watcher: box.querySelector("#st-watcher").checked,
        update_manifest_url: box.querySelector("#st-update-url").value.trim(),
        auto_overlay_on_play: box.querySelector("#st-auto-ov").checked,
        auto_boost_on_play: box.querySelector("#st-bb").checked,
        auto_boost_after_play: box.querySelector("#st-ba").checked,
        auto_power_plan: box.querySelector("#st-pp").checked,
        sfx_enabled: box.querySelector("#st-sfx").checked,
        snow_enabled: box.querySelector("#st-snow").checked,
        auto_start: box.querySelector("#st-startup").checked,
      };
      const r = await api("/api/settings", { method: "POST", body: JSON.stringify(patch) });
      if (r.ok) {
        state.settings = r.settings;
        window.ML_I18N?.applyLanguage(state.settings.language || "fa");
        applyThemeSettings();
        renderAll();
        closeModal();
        toast(state.settings.language === "en" ? "Settings saved ✅" : "ذخیره شد ✅");
      }
    });
  }

  /* ===== Spotlight ===== */
  function openSpotlight() { $("#spotlight-backdrop").classList.remove("hidden"); $("#spotlight-input").value = ""; state.spIndex = 0; renderSpotlight(""); setTimeout(() => $("#spotlight-input").focus(), 20); }
  function closeSpotlight() { $("#spotlight-backdrop").classList.add("hidden"); }
  function renderSpotlight(q) {
    const low = q.trim().toLowerCase();
    state.spItems = state.items.filter((x) => !low || `${x.title} ${x.category} ${x.platform}`.toLowerCase().includes(low)).slice(0, 14);
    const kindIcon = { game: "🎮", launcher: "🚀", software: "🧩" };
    $("#spotlight-results").innerHTML = state.spItems.map((it, i) => `<div class="sp-item ${i === state.spIndex ? "active" : ""}" data-idx="${i}">${it.icon_url || it.cover_url ? `<img src="${it.icon_url || it.cover_url}" />` : fallbackIconHtml(it)}<div style="flex:1"><div style="font-weight:700">${esc(it.title)}</div><div class="muted">${kindIcon[it.kind] || ""} ${esc(PLATFORM_LABELS[it.platform] || it.category || "")}</div></div></div>`).join("");
    $("#spotlight-results").querySelectorAll(".sp-item").forEach((el) => el.addEventListener("click", () => { const it = state.spItems[Number(el.dataset.idx)]; closeSpotlight(); if (it) launchItem(it.id); }));
  }

  /* ===== PS5-Style Big Picture Mode ===== */
  function openFullscreen() {
    const list = filteredItems();
    if (!list.length) return toast("لیست خالی است", "", "error");
    playSfx("confirm");
    state.fsOpen = true;
    state.fsIndex = Math.max(0, list.findIndex((x) => x.id === state.selectedId));
    $("#fullscreen-overlay").classList.remove("hidden");
    renderFullscreen();
    startGamepadLoop();
  }
  function closeFullscreen() {
    playSfx("move"); state.fsOpen = false;
    $("#fullscreen-overlay").classList.add("hidden");
    if (state.gpTimer) { cancelAnimationFrame(state.gpTimer); state.gpTimer = null; }
  }
  function renderFullscreen() {
    const list = filteredItems();
    if (!list.length) return;
    state.fsIndex = (state.fsIndex + list.length) % list.length;
    const active = list[state.fsIndex];
    const bg = active.hero_url || active.cover_url || "";
    $("#fs-bg").style.backgroundImage = bg ? `url("${bg}")` : "none";
    const logo = $("#fs-logo");
    if (active.logo_url) { logo.src = active.logo_url; logo.classList.remove("hidden"); $("#fs-title").classList.add("hidden"); }
    else { logo.classList.add("hidden"); $("#fs-title").classList.remove("hidden"); $("#fs-title").textContent = active.title; }
    $("#fs-meta").innerHTML = `<span class="badge badge-platform">${esc(PLATFORM_LABELS[active.platform] || active.platform)}</span>${active.release_year ? `<span class="badge">${toFa(active.release_year)}</span>` : ""}<span class="badge">⏱ ${fmtPlaytime(active.playtime_seconds)}</span>`;
    $("#fs-clock").textContent = fmtTime(Date.now() / 1000);
    const isXbox = state.settings.controller_profile === "xbox";
    const fsRun = isItemRunning(active.id);
    const fsBtn = $("#fs-play");
    if (fsBtn) {
      fsBtn.classList.toggle("is-running", fsRun);
      fsBtn.textContent = fsRun ? `■ ${stopLabelFor(active)}` : `▶ ${playLabelFor(active)}`;
    }
    $("#fs-ctrl-badge").textContent = isXbox ? "Xbox" : "PS4";
    $("#fs-prompts").innerHTML = `<span><span class="ps5-key">${isXbox ? "A" : "✕"}</span>${fsRun ? "بستن" : "اجرا"}</span><span><span class="ps5-key">${isXbox ? "B" : "○"}</span>خروج</span><span><span class="ps5-key">${isXbox ? "Y" : "△"}</span>Boost رم</span>`;
    const rail = $("#fs-carousel"); rail.innerHTML = "";
    list.forEach((it, idx) => {
      const tile = document.createElement("div"); tile.className = `ps5-tile ${idx === state.fsIndex ? "active" : ""}`;
      tile.innerHTML = it.cover_url || it.icon_url ? `<img src="${it.icon_url || it.cover_url}" alt="${esc(it.title)}" />` : fallbackIconHtml(it);
      tile.addEventListener("click", () => { playSfx("move"); state.fsIndex = idx; renderFullscreen(); });
      rail.appendChild(tile);
    });
    rail.querySelector(".ps5-tile.active")?.scrollIntoView({ inline: "center", behavior: "smooth", block: "nearest" });
  }
  function startGamepadLoop() {
    const step = () => {
      if (!state.fsOpen) return;
      const gp = (navigator.getGamepads ? navigator.getGamepads() : []).find(Boolean);
      const now = performance.now();
      if (gp && now - state.gpLastMove > 210) {
        const ax = gp.axes?.[0] || 0;
        if (gp.buttons?.[14]?.pressed || ax < -0.55) { playSfx("move"); rumble(0.15, 0.1, 50); state.fsIndex++; renderFullscreen(); state.gpLastMove = now; }
        else if (gp.buttons?.[15]?.pressed || ax > 0.55) { playSfx("move"); rumble(0.15, 0.1, 50); state.fsIndex--; renderFullscreen(); state.gpLastMove = now; }
        else if (gp.buttons?.[0]?.pressed) { const it = filteredItems()[state.fsIndex]; if (it) togglePlayOrStopItem(it.id); state.gpLastMove = now + 450; }
        else if (gp.buttons?.[1]?.pressed) { closeFullscreen(); return; }
        else if (gp.buttons?.[3]?.pressed) { runQuickBoost(false); state.gpLastMove = now + 600; }
      }
      state.gpTimer = requestAnimationFrame(step);
    };
    state.gpTimer = requestAnimationFrame(step);
  }

  /* ===== Toggle Native Overlay ===== */
  async function toggleOverlay() {
    const r = await api("/api/system/overlay", { method: "POST", body: JSON.stringify({}) });
    state.system.overlay_running = !!r.running;
    $("#btn-overlay").classList.toggle("active-toggle", state.system.overlay_running);
    toast(r.running ? "HUD / FPS Overlay روشن شد 🖥" : "HUD خاموش شد", r.running ? "F9: خاموش/روشن • Shift+F9: تغییر گوشه صفحه" : "F9: روشن کردن", "boost");
  }

  async function cycleOverlayCorner() {
    const r = await api("/api/system/overlay/cycle", { method: "POST", body: JSON.stringify({}) });
    if (r.corner) state.settings.overlay_corner = r.corner;
    state.system.overlay_running = !!r.running;
    $("#btn-overlay")?.classList.toggle("active-toggle", state.system.overlay_running);
    syncOverlayControls();
    toast("موقعیت HUD تغییر کرد 🖥", `گوشه: ${r.corner_label || r.corner} (Shift+F9)`, "boost");
  }

  function syncOverlayControls() {
    const curCorner = state.settings.overlay_corner || "top-left";
    const curStyle = state.settings.overlay_style || "full";
    const curOp = Number(state.settings.overlay_opacity ?? 84);
    $$("[data-ov-corner]").forEach((b) => {
      b.className = `btn ${b.dataset.ovCorner === curCorner ? "btn-primary" : "btn-glass"}`;
    });
    $$("[data-ov-style]").forEach((b) => {
      b.className = `btn ${b.dataset.ovStyle === curStyle ? "btn-primary" : "btn-glass"}`;
    });
    if ($("#ov-opacity")) $("#ov-opacity").value = String(curOp);
    if ($("#ov-op-lbl")) $("#ov-op-lbl").textContent = `${toFa(curOp)}٪`;
  }

  /* ===== Feature 4: Gamer Profile Card & Modal ===== */
  function renderGamerCard(profile) {
    if (!profile) return;
    state.gamerProfile = profile;
    const av = $("#gc-avatar");
    if (av) {
      av.innerHTML = profile.has_avatar
        ? `<img src="/api/profile/avatar?v=${Date.now()}" alt="" />`
        : esc(profile.emoji || "🎮");
    }
    if ($("#gc-name")) $("#gc-name").textContent = profile.name || "GAMER";
    if ($("#gc-level")) $("#gc-level").textContent = `LVL ${toFa(profile.level || 1)}`;
    if ($("#gc-rank")) $("#gc-rank").textContent = profile.rank || "تازه‌کار";
    if ($("#gc-xp-fill")) $("#gc-xp-fill").style.width = `${Math.max(4, profile.xp_pct || 0)}%`;
  }

  async function refreshGamerProfile() {
    const r = await api("/api/profile");
    if (r.ok && r.profile) renderGamerCard(r.profile);
  }

  async function openGamerProfileModal() {
    const r = await api("/api/profile");
    const p = r.profile || state.gamerProfile;
    if (!p) return;
    renderGamerCard(p);
    const emojis = ["🎮", "👑", "🔥", "⚡", "🐺", "🦅", "💀", "🎄", "🐉", "🚀"];
    let chosenEmoji = p.emoji || "🎮";
    const box = openModal(`
      <div class="modal-header"><h2>🪪 کارت پروفایل گیمر</h2><button class="icon-btn" data-close-modal>✕</button></div>
      <div style="display:flex; align-items:center; gap:16px; padding:14px; border-radius:14px; background:rgba(255,255,255,0.05); border:1px solid var(--border); margin-bottom:14px;">
        <div id="pm-avatar" class="gc-avatar" style="width:68px;height:68px;font-size:34px;">${p.has_avatar ? `<img src="/api/profile/avatar?v=${Date.now()}" />` : esc(chosenEmoji)}</div>
        <div style="flex:1">
          <div style="display:flex; align-items:center; gap:8px;">
            <strong style="font-size:19px">${esc(p.name)}</strong>
            <span class="gc-lvl" style="font-size:12px; padding:2px 9px;">LVL ${toFa(p.level)}</span>
          </div>
          <div class="muted" style="margin:3px 0 6px;">${esc(p.rank)} • ${toFa(p.xp)} XP (${toFa(p.xp_in_level)}/${toFa(p.xp_next)})</div>
          <div class="gc-xp-bar" style="height:8px;"><div class="gc-xp-fill" style="width:${Math.max(4, p.xp_pct)}%"></div></div>
        </div>
      </div>
      <div class="form-grid">
        <div class="form-group">
          <label>نام گیمری</label>
          <input id="pm-name" class="input" value="${esc(p.name)}" maxlength="24" />
        </div>
        <div class="form-group">
          <label>آواتار تصویری</label>
          <div style="display:flex; gap:6px;">
            <button id="pm-upload-av" class="btn btn-glass" style="flex:1">انتخاب عکس...</button>
            <button id="pm-clear-av" class="btn btn-danger" title="حذف عکس">✕</button>
          </div>
        </div>
        <div class="form-group full">
          <label>یا انتخاب آیکون سریع</label>
          <div class="emoji-picks">${emojis.map((em) => `<button class="emoji-btn ${em === chosenEmoji ? "active" : ""}" data-em="${em}">${em}</button>`).join("")}</div>
        </div>
      </div>
      <div class="detail-card" style="margin-top:14px;">
        <h3>نشان‌های گیمینگ (${toFa(p.unlocked_badges)} / ${toFa(p.badges.length)})</h3>
        <div class="badges-grid">${p.badges.map((b) => `<div class="badge-tile ${b.unlocked ? "unlocked" : ""}"><div class="badge-tile-ic">${b.icon}</div><div class="badge-tile-t">${esc(b.title)}</div><div class="badge-tile-d">${esc(b.desc)}</div></div>`).join("")}</div>
      </div>
      <div class="modal-footer">
        <button class="btn btn-glass" data-close-modal>بستن</button>
        <button id="pm-save" class="btn btn-primary">ذخیره پروفایل</button>
      </div>
    `, true);

    box.querySelectorAll("[data-em]").forEach((btn) => {
      btn.addEventListener("click", () => {
        chosenEmoji = btn.dataset.em;
        box.querySelectorAll("[data-em]").forEach((x) => x.classList.toggle("active", x === btn));
        box.querySelector("#pm-avatar").innerHTML = esc(chosenEmoji);
      });
    });
    box.querySelector("#pm-upload-av").addEventListener("click", async () => {
      const f = await api("/api/pick_file?kind=image");
      if (!f.path) return;
      const ur = await api("/api/profile/avatar", { method: "POST", body: JSON.stringify({ path: f.path }) });
      if (ur.ok && ur.profile) {
        renderGamerCard(ur.profile);
        box.querySelector("#pm-avatar").innerHTML = `<img src="/api/profile/avatar?v=${Date.now()}" />`;
        toast("آواتار بروز شد ✨");
      }
    });
    box.querySelector("#pm-clear-av").addEventListener("click", async () => {
      const ur = await api("/api/profile", { method: "POST", body: JSON.stringify({ clear_avatar: true, emoji: chosenEmoji }) });
      if (ur.ok && ur.profile) { renderGamerCard(ur.profile); box.querySelector("#pm-avatar").innerHTML = esc(chosenEmoji); }
    });
    box.querySelector("#pm-save").addEventListener("click", async () => {
      const nm = box.querySelector("#pm-name").value.trim() || "GAMER";
      const ur = await api("/api/profile", { method: "POST", body: JSON.stringify({ name: nm, emoji: chosenEmoji }) });
      if (ur.ok && ur.profile) { renderGamerCard(ur.profile); closeModal(); toast("پروفایل ذخیره شد ✅", `${nm} • LVL ${toFa(ur.profile.level)}`); }
    });
  }

  /* ===== Feature 5: Pre-Game Kill Switch ===== */
  async function refreshKillList() {
    const wrap = $("#kill-apps-list");
    if (!wrap) return;
    wrap.innerHTML = `<div class="muted">در حال بررسی برنامه‌های باز...</div>`;
    const r = await api("/api/system/kill_list");
    const apps = r.apps || [];
    if (!apps.length) {
      wrap.innerHTML = `<div class="muted">برنامه اضافی سنگینی در حال اجرا نیست ✅</div>`;
      return;
    }
    wrap.innerHTML = apps.map((a) => `
      <label class="kill-row">
        <span style="display:flex;align-items:center;gap:7px;min-width:0;">
          <input type="checkbox" value="${esc(a.exe)}" ${a.is_recommended ? "checked" : ""} />
          <span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${esc(a.label)} ${a.count > 1 ? `(${toFa(a.count)})` : ""}</span>
        </span>
        <span class="mb">${toFa(a.mb)} MB</span>
      </label>
    `).join("");
  }

  /* ===== Bootstrap & Wiring ===== */
  async function bootstrap() {
    const data = await api("/api/bootstrap");
    if (!data.ok) return;
    state.appName = data.app_name || "Midnight Launcher";
    state.version = data.version || "1.0.0";
    if (state.settings.theme === "yalda") state.settings.theme = "winter";
    applyCustomThemeVars();
    state.items = data.items || [];
    state.runningIds = new Set((data.running_ids || []).map((x) => Number(x)));
    state.settings = data.settings || {};
    state.gamerProfile = data.gamer_profile || null;
    state.wise = { memory: data.memory || data.wise?.memory || {} };
    state.isBoosted = !!data.is_boosted;
    state.system = data.system || state.system;
    document.title = state.appName;
    $("#brand-title").textContent = state.appName;
    $("#brand-sub").textContent = "بازی‌ها • لانچرها • نرم‌افزارها";
    $("#brand-icon").src = "/my_games.png";
    $("#version-pill").textContent = `نسخه نهایی ${toFa(state.version)}`;
    renderGamerCard(state.gamerProfile);
    updateMiniRam(state.wise.memory, state.system.cpu);
    renderAll();
    const initialLang = data.settings?.language || (window.ML_I18N ? window.ML_I18N.getLanguage() : "fa");
    window.ML_I18N?.applyLanguage(initialLang);
    state.settings.language = initialLang;
  }

  function wireEvents() {
    let searchTimer = null;
    $("#search-input").addEventListener("input", (e) => {
      state.search = e.target.value;
      $("#btn-clear-search").classList.toggle("hidden", !state.search);
      clearTimeout(searchTimer);
      searchTimer = setTimeout(renderAll, 85);
    });
    $("#btn-clear-search").addEventListener("click", () => { state.search = ""; $("#search-input").value = ""; $("#btn-clear-search").classList.add("hidden"); renderAll(); });
    $("#sort-select").addEventListener("change", (e) => { state.sort = e.target.value; renderAll(); });
    $$(".view-btn").forEach((b) => b.addEventListener("click", () => { state.view = b.dataset.view; api("/api/settings", { method: "POST", body: JSON.stringify({ default_view: state.view }) }); renderAll(); }));
    $("#card-size-select").addEventListener("input", (e) => { state.settings.card_size = { "1": "small", "2": "medium", "3": "large" }[e.target.value] || "medium"; applyThemeSettings(); api("/api/settings", { method: "POST", body: JSON.stringify({ card_size: state.settings.card_size }) }); });

    $("#btn-scan").addEventListener("click", triggerScan);
    $("#gamer-card-btn")?.addEventListener("click", openGamerProfileModal);
    $("#btn-cracked-scan").addEventListener("click", openCrackedScanModal);
    $("#btn-add").addEventListener("click", openAddModal);
    $("#btn-quick-boost").addEventListener("click", () => { state.primaryTab = "optimize"; renderAll(); });
    $("#btn-ram-widget").addEventListener("click", () => { state.primaryTab = "optimize"; renderAll(); });
    $("#btn-stats").addEventListener("click", openStatsModal);
    $("#btn-controller").addEventListener("click", openControllerModal);
    $("#btn-overlay").addEventListener("click", toggleOverlay);
    $("#btn-sfx").addEventListener("click", async () => {
      state.settings.sfx_enabled = state.settings.sfx_enabled === false;
      await api("/api/settings", { method: "POST", body: JSON.stringify({ sfx_enabled: state.settings.sfx_enabled }) });
      applyThemeSettings();
      if (state.settings.sfx_enabled) playSfx("confirm");
    });
    $("#btn-theme").addEventListener("click", openThemeModal);
    $("#btn-lang")?.addEventListener("click", async () => {
      const next = (state.settings.language || window.__ML_LANG || "fa") === "en" ? "fa" : "en";
      state.settings.language = next;
      window.ML_I18N?.applyLanguage(next);
      renderAll();
      await api("/api/settings", { method: "POST", body: JSON.stringify({ language: next }) });
      toast(next === "en" ? "Language switched to English" : "زبان برنامه فارسی شد", "", "success", 2200);
    });
    $("#btn-fullscreen").addEventListener("click", openFullscreen);
    $("#btn-settings").addEventListener("click", openSettingsModal);
    $("#version-pill")?.addEventListener("click", openSettingsModal);

    $$("[data-close]").forEach((b) => b.addEventListener("click", () => $(`#${b.dataset.close}`).classList.add("hidden")));

    $("#fs-exit").addEventListener("click", closeFullscreen);
    $("#fs-play").addEventListener("click", () => { const it = filteredItems()[state.fsIndex]; if (it) togglePlayOrStopItem(it.id); });
    $("#fs-boost").addEventListener("click", () => runQuickBoost(null));
    $("#fs-overlay-btn").addEventListener("click", toggleOverlay);

    // Only close modal/spotlight when BOTH mousedown AND click happened on the backdrop (never while dragging text out of an input!)
    let modalDownOnBackdrop = false;
    $("#modal-backdrop").addEventListener("mousedown", (e) => { modalDownOnBackdrop = (e.target.id === "modal-backdrop"); });
    $("#modal-backdrop").addEventListener("click", (e) => {
      if (modalDownOnBackdrop && e.target.id === "modal-backdrop") closeModal();
      modalDownOnBackdrop = false;
    });
    let spotDownOnBackdrop = false;
    $("#spotlight-backdrop").addEventListener("mousedown", (e) => { spotDownOnBackdrop = (e.target.id === "spotlight-backdrop"); });
    $("#spotlight-backdrop").addEventListener("click", (e) => {
      if (spotDownOnBackdrop && e.target.id === "spotlight-backdrop") closeSpotlight();
      spotDownOnBackdrop = false;
    });
    $("#spotlight-input").addEventListener("input", (e) => { state.spIndex = 0; renderSpotlight(e.target.value); });
    $("#spotlight-input").addEventListener("keydown", (e) => {
      if (e.key === "ArrowDown") { e.preventDefault(); state.spIndex = Math.min(state.spItems.length - 1, state.spIndex + 1); renderSpotlight(e.target.value); }
      else if (e.key === "ArrowUp") { e.preventDefault(); state.spIndex = Math.max(0, state.spIndex - 1); renderSpotlight(e.target.value); }
      else if (e.key === "Enter") { const it = state.spItems[state.spIndex]; closeSpotlight(); if (it) launchItem(it.id); }
    });

    window.addEventListener("keydown", (e) => {
      if (e.key === "F9" && e.shiftKey) { e.preventDefault(); cycleOverlayCorner(); return; }
      if (e.key === "F9") { e.preventDefault(); toggleOverlay(); return; }
      if ((e.ctrlKey && e.code === "Space") || (e.ctrlKey && e.key.toLowerCase() === "k")) { e.preventDefault(); openSpotlight(); return; }
      if (e.key === "Escape") {
        if (!$("#spotlight-backdrop").classList.contains("hidden")) closeSpotlight();
        else if (!$("#modal-backdrop").classList.contains("hidden")) closeModal();
        else if (state.fsOpen) closeFullscreen();
        return;
      }
      if (state.fsOpen) {
        if (e.key === "ArrowLeft") { playSfx("move"); state.fsIndex++; renderFullscreen(); }
        else if (e.key === "ArrowRight") { playSfx("move"); state.fsIndex--; renderFullscreen(); }
        else if (e.key === "Enter") { const it = filteredItems()[state.fsIndex]; if (it) togglePlayOrStopItem(it.id); }
        else if (e.key.toLowerCase() === "y") runQuickBoost(false);
      }
    });

    setInterval(async () => {
      updateClockCountdown();
      try {
        const r = await api("/api/heartbeat");
        if (r.memory || r.cpu !== undefined) updateMiniRam(r.memory, r.cpu);
        if (r.overlay_running !== undefined) {
          state.system.overlay_running = !!r.overlay_running;
          $("#btn-overlay")?.classList.toggle("active-toggle", state.system.overlay_running);
        }
        if (r.running_ids && syncRunningIdsFromList(r.running_ids)) {
          renderAll();
          if (state.fsOpen) renderFullscreen();
        }
        // Live controller status bar (name + battery if reported by browser Gamepad API)
        const ctrlPill = $("#ctrl-status-pill");
        if (ctrlPill) {
          const gp = (navigator.getGamepads ? Array.from(navigator.getGamepads()) : []).find(Boolean);
          if (gp) {
            ctrlPill.style.display = "inline-flex";
            const shortNm = (gp.id || "Gamepad").split("(")[0].trim().slice(0, 18);
            const prof = state.settings.controller_profile === "xbox" ? "Xbox" : "PS4";
            ctrlPill.textContent = `🎮 ${shortNm} (${prof})`;
          } else {
            ctrlPill.style.display = "none";
          }
        }
        if (r.summary) openPostGameSummaryModal(r.summary);
        if (r.toast) { toast(r.toast.title, r.toast.message, r.toast.type || "boost", 6000); refreshItems(); }
      } catch {}
    }, 3500);
  }

  document.addEventListener("DOMContentLoaded", () => { wireEvents(); bootstrap(); });
})();
