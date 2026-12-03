"use strict";

/* ---------------- подсветка синтаксиса VHDL ---------------- */
const VHDL_KW = new Set(`abs access after alias all and architecture array assert attribute begin block body buffer bus
case component configuration constant disconnect downto else elsif end entity exit file for function generate generic
group guarded if impure in inertial inout is label library linkage literal loop map mod nand new next nor not null of on
open or others out package port postponed procedure process pure range record register reject rem report return rol ror
select severity signal shared sla sll sra srl subtype then to transport type unaffected units until use variable wait when
while with xnor xor`.split(/\s+/));
const VHDL_TYPES = new Set(`std_logic std_logic_vector std_ulogic std_ulogic_vector bit bit_vector integer natural
positive boolean string unsigned signed real time character`.split(/\s+/));
const VHDL_FUNCS = new Set(`rising_edge falling_edge to_unsigned to_signed to_integer resize std_logic_vector
conv_integer conv_std_logic_vector`.split(/\s+/));

function esc(s) {
  return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}

function highlightVHDL(src) {
  const re = /(--[^\n]*)|("(?:[^"\n])*")|('(?:.)')|(\b\d+(?:\.\d+)?\b)|([A-Za-z_][A-Za-z0-9_]*)|([\s\S])/g;
  let out = "", m;
  while ((m = re.exec(src)) !== null) {
    if (m[1]) out += `<span class="hl-com">${esc(m[1])}</span>`;
    else if (m[2]) out += `<span class="hl-str">${esc(m[2])}</span>`;
    else if (m[3]) out += `<span class="hl-str">${esc(m[3])}</span>`;
    else if (m[4]) out += `<span class="hl-num">${m[4]}</span>`;
    else if (m[5]) {
      const w = m[5].toLowerCase();
      if (VHDL_KW.has(w)) out += `<span class="hl-kw">${m[5]}</span>`;
      else if (VHDL_TYPES.has(w)) out += `<span class="hl-type">${m[5]}</span>`;
      else if (VHDL_FUNCS.has(w)) out += `<span class="hl-fn">${m[5]}</span>`;
      else out += m[5];
    } else out += esc(m[6]);
  }
  return out;
}

function highlightEl(el) {
  if (el.classList.contains("hl-done")) return;
  el.innerHTML = highlightVHDL(el.textContent);
  el.classList.add("hl-done");
}

let hlObserver = null;

function highlightAll(root) {
  const els = (root || document).querySelectorAll("pre.vhdl:not(.hl-done)");
  if (!("IntersectionObserver" in window)) { els.forEach(highlightEl); return; }
  if (!hlObserver) {
    hlObserver = new IntersectionObserver(entries => entries.forEach(en => {
      if (en.isIntersecting) { highlightEl(en.target); hlObserver.unobserve(en.target); }
    }), { rootMargin: "800px 0px" });
  }
  els.forEach(el => hlObserver.observe(el));
}

/* ---------------- проверка ответов ---------------- */
function normalize(s) {
  return String(s).trim().toLowerCase().replace(/\u0451/g, "е").replace(/,/g, ".")
    .replace(/["']/g, "").split(/\s+/).filter(Boolean).join(" ");
}

/* Состояние вопросов хранится в памяти, чтобы счет и навигация не опрашивали DOM всего теста. */
const QSTATE = new Map();   // article.q -> {status, answered, nav}
let scoreQueued = false;

function qState(q) {
  let s = QSTATE.get(q);
  if (!s) { s = { status: q.dataset.status || "", answered: false, nav: null }; QSTATE.set(q, s); }
  return s;
}

function setStatus(q, status) {
  status = status || "";
  const s = qState(q);
  s.answered = !!status || isAnswered(q);
  if (s.status !== status || q.dataset.status !== status) {
    s.status = status;
    q.dataset.status = status;
    q.classList.toggle("st-ok", status === "ok");
    q.classList.toggle("st-bad", status === "bad");
    q.classList.toggle("st-self", status === "pending");
    q.querySelector(".q-status").textContent =
      { ok: "✓ верно", bad: "✗ неверно", pending: "оцените ответ" }[status] || "";
  }
  if (s.nav) {
    const cls = status || (s.answered ? "answered" : "");
    if (s.nav.dataset.cls !== cls) {
      if (s.nav.dataset.cls) s.nav.classList.remove(s.nav.dataset.cls);
      if (cls) s.nav.classList.add(cls);
      s.nav.dataset.cls = cls;
    }
  }
  syncRetry(q);
  scheduleScore();
}

function scheduleScore() {
  if (scoreQueued) return;
  scoreQueued = true;
  requestAnimationFrame(() => { scoreQueued = false; updateScore(); });
}

function syncChecked(q) {
  q.querySelectorAll(".opt").forEach(o => o.classList.toggle("is-checked", o.querySelector("input").checked));
}

function syncRetry(q) {
  const b = q.querySelector('[data-act="retry"]');
  if (b) b.classList.toggle("hidden", !q.dataset.status && q.querySelector(".answer-block").classList.contains("hidden"));
}

function isAnswered(q) {
  const t = q.dataset.qtype;
  if (t === "short") return q.querySelector(".short-input").value.trim() !== "";
  if (t === "open" || t === "code") return q.querySelector(".user-answer").value.trim() !== "";
  return q.querySelectorAll(".opt input:checked").length > 0;
}

function reveal(q) {
  q.querySelector(".answer-block").classList.remove("hidden");
  highlightAll(q);
  syncRetry(q);
}

function checkQuestion(q) {
  const t = q.dataset.qtype;
  const correct = JSON.parse(q.dataset.correct || "[]");
  if (t === "open" || t === "code") {
    reveal(q);
    if (!q.dataset.status) setStatus(q, "pending");
    return;
  }
  if (t === "short") {
    const accept = JSON.parse(q.dataset.accept || "[]");
    const val = normalize(q.querySelector(".short-input").value);
    setStatus(q, accept.includes(val) ? "ok" : "bad");
    q.querySelector(".short-input").disabled = true;
    reveal(q);
    return;
  }
  const chosen = [...q.querySelectorAll(".opt input:checked")].map(i => +i.value).sort((a, b) => a - b);
  const box = q.querySelector(".options");
  if (box) box.inert = true;
  q.querySelectorAll(".opt").forEach(o => {
    if (correct.includes(+o.dataset.i)) o.classList.add("opt-correct");
    else if (o.classList.contains("is-checked")) o.classList.add("opt-wrong");
  });
  const ok = chosen.length === correct.length && chosen.every((v, k) => v === correct[k]);
  setStatus(q, ok ? "ok" : "bad");
  reveal(q);
}

function resetQuestion(q, keepText = false) {
  const s = qState(q);
  if (!s.status && !s.answered && q.querySelector(".answer-block").classList.contains("hidden")) return;
  q.querySelectorAll("input, textarea").forEach(i => {
    i.disabled = false;
    if (i.type === "radio" || i.type === "checkbox") i.checked = false;
    else if (!keepText) i.value = "";
  });
  q.querySelectorAll(".opt-correct, .opt-wrong, .is-checked").forEach(o => o.classList.remove("opt-correct", "opt-wrong", "is-checked"));
  const box = q.querySelector(".options");
  if (box) box.inert = false;
  q.querySelector(".answer-block").classList.add("hidden");
  setStatus(q, "");
}

/* Массовые действия выполняются порциями: сначала вопросы рядом с экраном, затем остальные. */
function runChunked(items, fn) {
  const vh = window.innerHeight;
  const dist = new Map(items.map(q => {
    const r = q.getBoundingClientRect();
    return [q, r.bottom < 0 ? -r.bottom : r.top > vh ? r.top - vh : 0];
  }));
  items = [...items].sort((a, b) => dist.get(a) - dist.get(b));
  let i = 0;
  (function step() {
    const end = Math.min(items.length, i + 80);
    while (i < end) fn(items[i++]);
    if (i < items.length) setTimeout(step, 0);
  })();
}

function updateScore() {
  const box = document.getElementById("score");
  if (!box) return;
  let total = 0, answered = 0, ok = 0, bad = 0, pending = 0;
  for (const s of QSTATE.values()) {
    total++;
    if (s.status || s.answered) answered++;
    if (s.status === "ok") ok++;
    else if (s.status === "bad") bad++;
    else if (s.status === "pending") pending++;
  }
  const graded = ok + bad;
  const pct = graded ? Math.round(100 * ok / total) : 0;
  box.innerHTML = `Отвечено: <b>${answered}</b> / ${total}<br>` +
    `Верно: <b class="c-ok">${ok}</b> · неверно: <b class="c-bad">${bad}</b>` +
    (pending ? `<br>ждут самооценки: ${pending}` : "") +
    (graded ? `<div class="bar"><span style="width:${pct}%"></span></div><b>${pct}%</b> от всех вопросов` : "");
}

function initTest() {
  highlightAll();
  const qs = [...document.querySelectorAll(".questions .q")];
  const navs = new Map([...document.querySelectorAll("#qnav a[data-n]")].map(a => [a.dataset.n, a]));
  qs.forEach(q => { qState(q).nav = navs.get(q.dataset.n) || null; });

  document.querySelectorAll(".questions").forEach(box => {
    box.addEventListener("click", e => {
      const b = e.target.closest("[data-act]");
      const q = b && b.closest(".q");
      if (!q) return;
      e.preventDefault();
      const act = b.dataset.act;
      if (act === "check" || act === "reveal") checkQuestion(q);
      else if (act === "self-ok") setStatus(q, "ok");
      else if (act === "self-bad") setStatus(q, "bad");
      else if (act === "retry") {
        resetQuestion(q, true);
        (q.querySelector(".opt input, .short-input, .user-answer") || q).focus();
      }
    });
    box.addEventListener("change", e => {
      const q = e.target.closest(".q");
      if (!q) return;
      if (e.target.closest(".opt")) syncChecked(q);
      setStatus(q, qState(q).status);
    });
    box.addEventListener("input", e => {
      const q = e.target.closest(".q");
      if (!q || e.target.closest(".opt")) return;
      const s = qState(q);
      if (!s.status && s.answered !== isAnswered(q)) setStatus(q, "");
    });
    box.addEventListener("keydown", e => {
      if (e.key === "Enter" && e.target.classList.contains("short-input")) checkQuestion(e.target.closest(".q"));
    });
  });

  const ca = document.getElementById("check-all");
  if (ca) ca.onclick = () => runChunked(qs.filter(q => !qState(q).status), checkQuestion);
  const ra = document.getElementById("reveal-all");
  if (ra) ra.onclick = () => runChunked(qs, reveal);
  const rs = document.getElementById("reset-all");
  if (rs) rs.onclick = () => { window.scrollTo(0, 0); runChunked(qs, q => resetQuestion(q)); };
  updateScore();
}

/* ---------------- форма генератора ---------------- */
function initGenerate() {
  const form = document.getElementById("gen-form");
  if (!form) return;
  const search = document.getElementById("tpl-search");
  const counter = document.getElementById("tpl-selected");
  const chapterBoxes = [...form.querySelectorAll('input[name="chapters"]')];

  function applyVisibility() {
    const term = (search.value || "").trim().toLowerCase();
    const chosen = chapterBoxes.filter(c => c.checked).map(c => c.value);
    form.querySelectorAll(".tpl-group, .topic-group").forEach(g => {
      g.classList.toggle("dim", chosen.length > 0 && !chosen.includes(g.dataset.chapter));
    });
    form.querySelectorAll(".tpl-item").forEach(it => {
      it.style.display = !term || it.dataset.search.includes(term) ? "" : "none";
    });
    const n = form.querySelectorAll('input[name="ids"]:checked').length;
    counter.textContent = n ? `выбрано: ${n}` : "";
  }
  search.addEventListener("input", applyVisibility);
  form.addEventListener("change", applyVisibility);
  form.querySelectorAll("[data-toggle-all]").forEach(b => b.addEventListener("click", () => {
    const boxes = [...form.querySelectorAll(`input[name="${b.dataset.toggleAll}"]`)];
    const all = boxes.every(x => x.checked);
    boxes.forEach(x => { x.checked = !all; });
    applyVisibility();
  }));
  applyVisibility();
}

/* ---------------- выпадающие списки ---------------- */
const SEL_ARROW = '<svg class="sel-arrow" viewBox="0 0 16 16"><path d="M4 6l4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>';

function enhanceSelect(select) {
  if (select.multiple || select.closest(".sel")) return;
  const box = document.createElement("div");
  box.className = "sel";
  select.parentNode.insertBefore(box, select);
  box.innerHTML = `<button type="button" class="sel-btn" aria-haspopup="listbox" aria-expanded="false">` +
    `<span class="sel-val"></span>${SEL_ARROW}</button><div class="sel-pop"><div class="sel-list" role="listbox"></div></div>`;
  box.appendChild(select);
  select.classList.add("sel-native");
  select.tabIndex = -1;
  select.setAttribute("aria-hidden", "true");

  const btn = box.querySelector(".sel-btn");
  const label = box.closest("label");
  const caption = label ? [...label.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join(" ").trim() : "";
  const val = box.querySelector(".sel-val");
  const pop = box.querySelector(".sel-pop");
  const list = box.querySelector(".sel-list");
  let filter = null;

  [...select.children].forEach(node => {
    const opts = node.tagName === "OPTGROUP" ? [...node.children] : [node];
    if (node.tagName === "OPTGROUP") {
      const g = document.createElement("div");
      g.className = "sel-group";
      g.textContent = node.label;
      list.appendChild(g);
    }
    opts.forEach(o => {
      const d = document.createElement("div");
      d.className = "sel-opt";
      d.setAttribute("role", "option");
      d.textContent = o.textContent;
      d.option = o;
      list.appendChild(d);
    });
  });
  const items = [...list.querySelectorAll(".sel-opt")];

  if (items.length > 12) {
    filter = document.createElement("input");
    filter.type = "search";
    filter.className = "sel-filter";
    filter.placeholder = "Найти…";
    pop.insertBefore(filter, list);
    filter.addEventListener("input", () => {
      const term = filter.value.trim().toLowerCase();
      items.forEach(d => d.classList.toggle("hidden", !!term && !d.textContent.toLowerCase().includes(term)));
      list.querySelectorAll(".sel-group").forEach(g => {
        let n = g.nextElementSibling, any = false;
        while (n && !n.classList.contains("sel-group")) { if (!n.classList.contains("hidden")) any = true; n = n.nextElementSibling; }
        g.classList.toggle("hidden", !any);
      });
      setActive(visible()[0]);
    });
    filter.addEventListener("keydown", onKey);
  }

  const visible = () => items.filter(d => !d.classList.contains("hidden"));
  let active = null;
  function setActive(d) {
    if (active) active.classList.remove("active");
    active = d || null;
    if (active) { active.classList.add("active"); active.scrollIntoView({ block: "nearest" }); }
  }
  function sync() {
    const o = select.options[select.selectedIndex];
    val.textContent = o ? o.textContent : "";
    if (caption) btn.setAttribute("aria-label", `${caption}: ${val.textContent}`);
    items.forEach(d => d.classList.toggle("selected", d.option === o));
  }
  function open() {
    if (box.classList.contains("open")) return;
    document.querySelectorAll(".sel.open").forEach(s => s.close());
    box.classList.add("open");
    btn.setAttribute("aria-expanded", "true");
    const r = btn.getBoundingClientRect();
    box.classList.toggle("up", window.innerHeight - r.bottom < 360 && r.top > window.innerHeight - r.bottom);
    if (filter) { filter.value = ""; filter.dispatchEvent(new Event("input")); filter.focus(); }
    setActive(items.find(d => d.classList.contains("selected")) || items[0]);
  }
  function close(focusBtn) {
    if (!box.classList.contains("open")) return;
    box.classList.remove("open");
    btn.setAttribute("aria-expanded", "false");
    if (focusBtn) btn.focus();
  }
  function choose(d) {
    if (!d) return;
    const changed = !d.option.selected;
    d.option.selected = true;
    sync();
    close(true);
    if (changed) select.dispatchEvent(new Event("change", { bubbles: true }));
  }
  function move(step) {
    const v = visible();
    if (!v.length) return;
    const i = v.indexOf(active);
    setActive(v[Math.max(0, Math.min(v.length - 1, i < 0 ? 0 : i + step))]);
  }
  let typed = "", typedAt = 0;
  function onKey(e) {
    const isOpen = box.classList.contains("open");
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      if (!isOpen) open(); else move(e.key === "ArrowDown" ? 1 : -1);
    } else if (e.key === "Home" && isOpen && e.target === btn) { e.preventDefault(); setActive(visible()[0]); }
    else if (e.key === "End" && isOpen && e.target === btn) { e.preventDefault(); setActive(visible().at(-1)); }
    else if (e.key === "Enter" || (e.key === " " && e.target === btn)) {
      e.preventDefault();
      if (isOpen) choose(active); else open();
    } else if (e.key === "Escape" && isOpen) { e.preventDefault(); close(true); }
    else if (e.key === "Tab" && isOpen) close(false);
    else if (e.target === btn && e.key.length === 1 && !e.ctrlKey && !e.metaKey && !e.altKey) {
      const now = Date.now();
      typed = (now - typedAt > 700 ? "" : typed) + e.key.toLowerCase();
      typedAt = now;
      const hit = items.find(d => d.textContent.toLowerCase().startsWith(typed));
      if (hit) { if (isOpen) setActive(hit); else choose(hit); }
    }
  }

  btn.addEventListener("click", () => box.classList.contains("open") ? close(true) : open());
  btn.addEventListener("keydown", onKey);
  list.addEventListener("mousemove", e => { const d = e.target.closest(".sel-opt"); if (d && d !== active) setActive(d); });
  pop.addEventListener("click", e => { if (e.target !== filter) e.preventDefault(); });
  list.addEventListener("click", e => choose(e.target.closest(".sel-opt")));
  select.addEventListener("change", sync);
  if (select.form) select.form.addEventListener("reset", () => setTimeout(sync));
  box.close = close;
  sync();
}

function enhanceSelects(root = document) {
  root.querySelectorAll("select").forEach(enhanceSelect);
}

document.addEventListener("click", e => {
  document.querySelectorAll(".sel.open").forEach(s => { if (!s.contains(e.target)) s.close(false); });
});
window.addEventListener("scroll", () => document.querySelectorAll(".sel.open").forEach(s => s.close(false)), { passive: true });
window.addEventListener("resize", () => document.querySelectorAll(".sel.open").forEach(s => s.close(false)));

document.addEventListener("DOMContentLoaded", () => { highlightAll(); enhanceSelects(); initGenerate(); });
