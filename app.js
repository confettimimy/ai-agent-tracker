/* 🤖 AI 에이전트 생태계 & 수혜주 분석 — 프런트엔드 (의존성 없음) */
(() => {
  "use strict";

  const DATA_URL = "./data/agent_stocks.json";

  const state = {
    stocks: [],
    stages: [],
    news: [],
    stageKey: "all",
    query: "",
    sort: "default",
  };

  const $ = (sel) => document.querySelector(sel);
  const gridEl = $("#grid");
  const stagesEl = $("#stages");
  const stageDetailEl = $("#stageDetail");
  const tabsEl = $("#tabs");
  const newsEl = $("#newsList");
  const emptyEl = $("#empty");
  const summaryEl = $("#summary");
  const updatedEl = $("#updated");
  const countEl = $("#resultCount");
  const searchEl = $("#search");
  const clearEl = $("#clear");
  const refreshEl = $("#refresh");

  /* ---------------- formatting ---------------- */
  const nf2 = (v) => v.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

  function fmtPrice(value, currency) {
    if (value === null || value === undefined || Number.isNaN(value)) return "—";
    if (currency === "KRW") return `₩${Math.round(value).toLocaleString("ko-KR")}`;
    const digits = value < 10 ? 3 : 2;
    return `$${value.toLocaleString("en-US", { minimumFractionDigits: digits, maximumFractionDigits: digits })}`;
  }

  function normPct(pct) {
    if (pct === null || pct === undefined || Number.isNaN(pct)) return null;
    return Math.abs(pct) < 0.005 ? 0 : pct;
  }

  function dirClass(pct) {
    if (pct === null) return "flat";
    if (pct > 0) return "up";
    if (pct < 0) return "down";
    return "flat";
  }

  function fmtPct(pct, withArrow = true) {
    if (pct === null) return "—";
    const arrow = withArrow ? (pct > 0 ? "▲ " : pct < 0 ? "▼ " : "– ") : "";
    const sign = pct > 0 ? "+" : "";
    return `${arrow}${sign}${nf2(pct)}%`;
  }

  function relTime(iso) {
    if (!iso) return "";
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return "";
    const min = Math.floor((Date.now() - d.getTime()) / 60000);
    if (min < 1) return "방금 전";
    if (min < 60) return `${min}분 전`;
    const hr = Math.floor(min / 60);
    if (hr < 24) return `${hr}시간 전`;
    const day = Math.floor(hr / 24);
    if (day < 7) return `${day}일 전`;
    return `${d.getMonth() + 1}월 ${d.getDate()}일`;
  }

  function escapeHTML(str) {
    return String(str ?? "").replace(/[&<>"']/g, (c) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    }[c]));
  }

  /* ---------------- sparkline ---------------- */
  function sparkline(values, cls) {
    const pts = (values || []).filter((v) => typeof v === "number" && Number.isFinite(v));
    if (pts.length < 2) return '<svg viewBox="0 0 112 44" aria-hidden="true"></svg>';
    const W = 112, H = 44, pad = 3;
    const min = Math.min(...pts);
    const max = Math.max(...pts);
    const span = max - min || 1;
    const stepX = (W - pad * 2) / (pts.length - 1);
    const coords = pts.map((v, i) => {
      const x = pad + i * stepX;
      const y = pad + (H - pad * 2) * (1 - (v - min) / span);
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    });
    const color = cls === "up" ? "var(--up)" : cls === "down" ? "var(--down)" : "var(--flat)";
    const gid = `g${Math.random().toString(36).slice(2, 8)}`;
    const line = coords.join(" ");
    const area = `${pad},${H - pad} ${line} ${(W - pad).toFixed(1)},${H - pad}`;
    return `<svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" aria-hidden="true">
      <defs><linearGradient id="${gid}" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="${color}" stop-opacity=".28"/>
        <stop offset="100%" stop-color="${color}" stop-opacity="0"/>
      </linearGradient></defs>
      <polygon points="${area}" fill="url(#${gid})"/>
      <polyline points="${line}" fill="none" stroke="${color}" stroke-width="1.9"
        stroke-linecap="round" stroke-linejoin="round"/>
    </svg>`;
  }

  /* ---------------- stage helpers ---------------- */
  function stageFor(key) {
    return state.stages.find((s) => s.key === key) || null;
  }
  function stageClass(key) {
    return `stage-${key}`;
  }

  /* ---------------- render: stages ---------------- */
  function renderStages() {
    const maxAbs = Math.max(0.1, ...state.stages.map((s) => Math.abs(s.avg_change_pct || 0)));
    stagesEl.innerHTML = state.stages.map((s) => {
      const pct = normPct(s.avg_change_pct);
      const active = state.stageKey === s.key;
      const width = Math.max(6, Math.round((Math.abs(pct || 0) / maxAbs) * 100));
      return `<button type="button" class="stage ${stageClass(s.key)}${active ? " is-active" : ""}"
          data-stage="${s.key}" aria-pressed="${active}"
          title="${escapeHTML(s.summary)}">
        <span class="s-icon" aria-hidden="true">${s.icon}</span>
        <span class="s-name">${escapeHTML(s.name)}</span>
        <span class="s-meta">
          <span class="s-pct ${dirClass(pct)}">${fmtPct(pct)}</span>
          <span class="s-count">${s.count}종목</span>
        </span>
        <span class="s-bar"><i style="width:${width}%"></i></span>
      </button>`;
    }).join("");
    renderStageDetail();
  }

  function renderStageDetail() {
    if (state.stageKey === "all") {
      stageDetailEl.textContent =
        `${state.stocks.length}개 종목을 밸류체인 ${state.stages.length}단계로 묶었습니다. 위 단계를 누르면 그 단계 종목만 볼 수 있어요.`;
      return;
    }
    const s = stageFor(state.stageKey);
    if (!s) { stageDetailEl.textContent = ""; return; }
    const updown = s.up !== null ? ` · 상승 ${s.up} / 하락 ${s.down}` : "";
    const month = s.avg_month_return_pct !== null
      ? ` · 1개월 평균 ${fmtPct(s.avg_month_return_pct, false)}`
      : "";
    stageDetailEl.innerHTML = `${s.icon} <b>${escapeHTML(s.summary)}</b><br>오늘 평균 ${fmtPct(normPct(s.avg_change_pct))}${updown}${month}`;
  }

  /* ---------------- render: tabs ---------------- */
  function renderTabs() {
    const items = [{ key: "all", label: "전체", count: state.stocks.length }].concat(
      state.stages.map((s) => ({ key: s.key, label: s.tab, count: s.count }))
    );
    tabsEl.innerHTML = items.map((it) => `
      <button type="button" class="tab${state.stageKey === it.key ? " is-active" : ""}"
        role="tab" aria-selected="${state.stageKey === it.key}" data-stage="${it.key}">
        ${escapeHTML(it.label)}<span class="cnt">${it.count}</span>
      </button>`).join("");
  }

  /* ---------------- render: stocks ---------------- */
  function visibleStocks() {
    const q = state.query.trim().toLowerCase();
    let list = state.stocks.filter((s) => {
      if (state.stageKey !== "all" && s.stage_key !== state.stageKey) return false;
      if (!q) return true;
      const stage = stageFor(s.stage_key);
      const hay = [s.symbol, s.name_ko, s.name_en, s.role, s.thesis, stage ? stage.name : ""]
        .join(" ").toLowerCase();
      return hay.includes(q);
    });
    if (state.sort === "change") {
      list = [...list].sort((a, b) => (b.change_pct ?? -999) - (a.change_pct ?? -999));
    } else if (state.sort === "month") {
      list = [...list].sort((a, b) => (b.month_return_pct ?? -999) - (a.month_return_pct ?? -999));
    }
    return list;
  }

  function cardHTML(s) {
    const pct = normPct(s.change_pct);
    const cls = dirClass(pct);
    const mPct = normPct(s.month_return_pct);
    const stage = stageFor(s.stage_key);
    const pill = stage ? `${stage.icon} ${stage.tab}` : "";
    return `<article class="card ${stageClass(s.stage_key)}">
      <div class="card-top">
        <div class="ident">
          <span class="ticker">${escapeHTML(s.symbol)}</span>
          <span class="name">${escapeHTML(s.name_ko)}</span>
          <span class="name-en">${escapeHTML(s.name_en)}</span>
        </div>
        <span class="stage-pill">${escapeHTML(pill)}</span>
      </div>
      <div class="card-body">
        <div class="price-block">
          <div class="price">${fmtPrice(s.price, s.currency)}</div>
          <span class="change ${cls}">${fmtPct(pct)}</span>
          ${s.prev_close ? `<span class="prev">전일 ${fmtPrice(s.prev_close, s.currency)}</span>` : ""}
        </div>
        <div class="spark">
          ${sparkline(s.spark, dirClass(mPct))}
          <span class="month ${dirClass(mPct)}">1개월 ${fmtPct(mPct, false)}</span>
        </div>
      </div>
      <div class="thesis">
        <span class="badge">🤖 AI 에이전트 수혜 포인트</span>
        <p>${escapeHTML(s.thesis)}</p>
      </div>
      <div class="card-foot">
        <span class="role-tag">${escapeHTML(s.role)}</span>
        <a class="yahoo" href="${s.yahoo_url}" target="_blank" rel="noopener"
           aria-label="${escapeHTML(s.name_ko)} 시세 (Yahoo Finance)">Yahoo Finance ↗</a>
      </div>
    </article>`;
  }

  function renderStocks() {
    const list = visibleStocks();
    gridEl.innerHTML = list.map(cardHTML).join("");
    emptyEl.hidden = list.length > 0;
    countEl.textContent = `${list.length}개 종목`;
  }

  /* ---------------- render: summary ---------------- */
  function renderSummary() {
    const withPct = state.stocks.filter((s) => s.change_pct !== null && s.change_pct !== undefined);
    if (!withPct.length) { summaryEl.innerHTML = ""; return; }
    const up = withPct.filter((s) => s.change_pct > 0).length;
    const down = withPct.filter((s) => s.change_pct < 0).length;
    const flat = withPct.length - up - down;
    const avg = withPct.reduce((a, s) => a + s.change_pct, 0) / withPct.length;
    summaryEl.innerHTML = `
      <span class="chip">오늘 평균 <b class="${dirClass(avg)}">${fmtPct(normPct(avg), false)}</b></span>
      <span class="chip up">상승 <b>${up}</b></span>
      <span class="chip down">하락 <b>${down}</b></span>
      <span class="chip">보합 <b>${flat}</b></span>`;
  }

  /* ---------------- render: news ---------------- */
  function renderNews() {
    if (!state.news.length) {
      newsEl.innerHTML = '<li class="empty">표시할 뉴스가 없습니다.</li>';
      return;
    }
    newsEl.innerHTML = state.news.map((n) => {
      const when = relTime(n.pub_date);
      const lang = String(n.lang || "").startsWith("ko") ? "KR" : "EN";
      return `<li class="news-item">
        <a href="${n.link}" target="_blank" rel="noopener">
          <div class="news-title">${escapeHTML(n.title)}</div>
          <div class="news-meta">
            <span class="lang">${lang}</span>
            ${n.source ? `<span class="src">${escapeHTML(n.source)}</span>` : ""}
            ${n.source && when ? "<span>·</span>" : ""}
            ${when ? `<span>${when}</span>` : ""}
          </div>
        </a>
      </li>`;
    }).join("");
  }

  /* ---------------- events ---------------- */
  function setStage(key) {
    state.stageKey = key;
    renderStages();
    renderTabs();
    renderStocks();
    const controls = document.querySelector(".controls");
    if (controls && window.scrollY > controls.offsetTop) {
      controls.scrollIntoView({ block: "start", behavior: "smooth" });
    }
  }

  stagesEl.addEventListener("click", (e) => {
    const btn = e.target.closest(".stage");
    if (!btn) return;
    setStage(state.stageKey === btn.dataset.stage ? "all" : btn.dataset.stage);
  });

  tabsEl.addEventListener("click", (e) => {
    const btn = e.target.closest(".tab");
    if (btn) setStage(btn.dataset.stage);
  });

  document.querySelectorAll(".sort-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.sort = btn.dataset.sort;
      document.querySelectorAll(".sort-btn").forEach((b) => b.classList.toggle("is-active", b === btn));
      renderStocks();
    });
  });

  let debounce;
  searchEl.addEventListener("input", () => {
    clearTimeout(debounce);
    debounce = setTimeout(() => {
      state.query = searchEl.value;
      clearEl.hidden = !searchEl.value;
      renderStocks();
    }, 90);
  });

  clearEl.addEventListener("click", () => {
    searchEl.value = "";
    state.query = "";
    clearEl.hidden = true;
    searchEl.focus();
    renderStocks();
  });

  refreshEl.addEventListener("click", () => load());

  /* ---------------- data ---------------- */
  async function load() {
    refreshEl.classList.add("spin");
    try {
      const res = await fetch(`${DATA_URL}?t=${Date.now()}`, { cache: "no-store" });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();

      state.stocks = Array.isArray(data.stocks) ? data.stocks : [];
      state.stages = Array.isArray(data.stages) ? data.stages : [];
      state.news = Array.isArray(data.news) ? data.news : [];

      updatedEl.textContent = data.updated_at ? `업데이트 ${data.updated_at} KST` : "업데이트 시각 정보 없음";
      if (data.market_note) $("#marketNote").textContent = data.market_note;

      renderStages();
      renderSummary();
      renderTabs();
      renderStocks();
      renderNews();
    } catch (err) {
      updatedEl.textContent = "데이터를 불러오지 못했습니다";
      gridEl.innerHTML = "";
      emptyEl.hidden = false;
      emptyEl.textContent = "시세 데이터를 불러오지 못했습니다. 잠시 후 새로고침해 주세요.";
      newsEl.innerHTML = '<li class="empty">뉴스를 불러오지 못했습니다.</li>';
      console.error(err);
    } finally {
      refreshEl.classList.remove("spin");
    }
  }

  load();
  setInterval(load, 5 * 60 * 1000);
})();
