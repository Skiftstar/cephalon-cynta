"use strict";

/* ------------------------------------------------------------------ *
 * State
 * ------------------------------------------------------------------ */
const STATUS = {
  done: { label: "Done", cls: "s-done" },
  unfinished: { label: "Unfinished", cls: "s-unfinished" },
  not_owned: { label: "Not owned", cls: "s-not_owned" },
  unknown: { label: "Unknown", cls: "s-unknown" },
};
const STATUS_ORDER = ["done", "unfinished", "not_owned", "unknown"];
const DEFAULT_FILTERS = {
  q: "", qLoc: false, qMat: true, status: [], category: "", type: "", prime: "",
  wish: "", tier: 0, sort: "name", view: "grid",
  page: "arsenal", setsShow: "all", setsHideUnowned: false, setsMode: "sets", setsSort: "progress", setsFarm: false, partsSort: "each", partsSpare: false,
};

let ITEMS = [];          // merged item + inventory records
let BY_KEY = new Map();
let META = {};
let PRIME = null;        // output/prime_parts.json (prime_scanner.py), or null
let F = loadFilters();
let openKey = null;

const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const fmt = (n) => (n == null ? "–" : Number(n).toLocaleString());
// backend address for every API / image request; override per browser with
// localStorage.setItem("wf.apiBase", "http://host:port")
// "" = the server that served this page (the Go backend serves web/ too)
const API_BASE = (localStorage.getItem("wf.apiBase") || "").replace(/\/+$/, "");
const imgUrl = (name) => API_BASE + "/img/" + encodeURIComponent(name);
const api = (k) => "/api/inventory/" + encodeURIComponent(k);

// variant families: Prime comes from the data flag, the rest from the name
const VARIANTS = { kuva: /\bkuva\b/i, tenet: /\btenet\b/i, coda: /\bcoda\b/i };
function variantOf(i) {
  if (i.prime) return "prime";
  for (const [v, re] of Object.entries(VARIANTS)) if (re.test(i.name)) return v;
  return "normal";
}

const BUILD_TAGS = [
  { id: "sp", label: "Steel Path", short: "SP" },
  { id: "icebind", label: "Icebind", short: "Icebind" },
  { id: "levelcap", label: "Level Cap", short: "Lvl Cap" },
];
const hasBuildStuff = (i) => !!(i.inv.notes || i.inv.builds.length);
// Tiers build on each other: Steel Path (1) < Icebind (2) < Level Cap (3).
// Stored as cumulative tags; the highest set tag is the build's tier.
const buildTier = (b) => (b.tags?.levelcap ? 3 : b.tags?.icebind ? 2 : b.tags?.sp ? 1 : 0);
const tierTags = (n) => ({ sp: n >= 1, icebind: n >= 2, levelcap: n >= 3 });
const itemTier = (i) => Math.max(0, ...i.inv.builds.map(buildTier));
// "Planned" = you want to make a build for this item later
const itemPlanned = (i) => !!i.inv.planned;
const plannedBadge = `<span class="tag bt-planned" title="Build planned for later">Planned</span>`;
const tierBadge = (n) => (n ? `<span class="tag bt-${BUILD_TAGS[n - 1].id}" title="${BUILD_TAGS.slice(0, n).map((t) => t.label).join(" + ")} viable">${BUILD_TAGS[n - 1].short}</span>` : "");

// wishlist only counts while an item isn't finished
const wished = (i) => i.inv.wishlist && i.inv.status !== "done";
// priority only means something for wishlisted items: 0 = plain ★, 1 low, 2 medium, 3 high
const prio = (i) => (wished(i) ? i.inv.priority || 0 : -1);
const PRIO = [
  { label: "★ Wishlist", short: "", cls: "p0" },
  { label: "★ Low", short: "Low", cls: "p1" },
  { label: "★ Medium", short: "Med", cls: "p2" },
  { label: "★ High", short: "High", cls: "p3" },
];

function blankEntry() {
  return { status: "unknown", notes: "", wishlist: false, priority: 0, planned: false, parts: {}, builds: [] };
}

/* ------------------------------------------------------------------ *
 * Data
 * ------------------------------------------------------------------ */
async function fetchJSON(url, opts = {}) {
  const r = await fetch(url.startsWith("/") ? API_BASE + url : url, opts);
  const body = await r.json().catch(() => ({}));
  if (!r.ok || body.ok === false) throw new Error(body.error || r.statusText);
  return body;
}

async function load() {
  const data = await fetchJSON("/api/items");
  META = data.meta || {};
  PRIME = data.primeParts || null;
  const inv = data.inventory || {};
  ITEMS = data.items.map((it) => ({ ...it, inv: { ...blankEntry(), ...(inv[it.key] || {}) } }));
  const known = new Set(ITEMS.map((i) => i.key));
  // scanned names without warframe-items data (e.g. AMP) still show up
  for (const [key, e] of Object.entries(inv)) {
    if (known.has(key)) continue;
    ITEMS.push({
      key, custom: true, name: titleCase(key), category: "Other", type: "Unlisted", mr: 0,
      components: [], drops: [], inv: { ...blankEntry(), ...e },
    });
  }
  ITEMS.forEach((i) => { i._search = searchText(i); i._variant = variantOf(i); });
  BY_KEY = new Map(ITEMS.map((i) => [i.key, i]));
  fillSelects();
  renderAll();
  if (data.refresh?.running) pollRefresh();
  else if (!ITEMS.length) toast("No item data yet — click <b>Refresh data</b>.", true);
}

// how many copies of a component are owned (true = all of them, for older entries)
function partOwned(inv, c) {
  const v = inv.parts[c.id];
  return v === true ? (c.count || 1) : Math.min(+v || 0, c.count || 1);
}

function titleCase(s) {
  return s.toLowerCase().replace(/\b\w/g, (c) => c.toUpperCase());
}

function searchText(i) {
  const locs = [];
  for (const c of i.components || []) for (const d of c.drops || []) locs.push(d.location);
  for (const d of i.drops || []) locs.push(d.location);
  const mats = (i.components || []).filter((c) => c.kind === "resource").map((c) => c.name);
  return { name: `${i.name} ${i.type || ""}`.toLowerCase(), loc: locs.join(" | ").toLowerCase(), mat: mats.join(" | ").toLowerCase() };
}

async function patch(key, body) {
  const item = BY_KEY.get(key);
  const res = await fetchJSON(api(key), {
    method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  });
  item.inv = { ...blankEntry(), ...res.entry };
  return item;
}

/* ------------------------------------------------------------------ *
 * Filters
 * ------------------------------------------------------------------ */
function loadFilters() {
  let f = { ...DEFAULT_FILTERS };
  try { Object.assign(f, JSON.parse(localStorage.getItem("wf.filters") || "{}")); } catch {}
  if (location.hash.length > 1) {
    try { Object.assign(f, JSON.parse(decodeURIComponent(location.hash.slice(1)))); } catch {}
  }
  if (typeof f.wish === "boolean") f.wish = f.wish ? "any" : "";
  if (Array.isArray(f.tags)) {  // old multi-checkbox filter
    // (runs before BUILD_TAGS is defined, so the tier order is spelled out here)
    f.tier = Math.max(0, ...f.tags.map((t) => ["sp", "icebind", "levelcap"].indexOf(t) + 1));
    delete f.tags;
  }
  for (const k of Object.keys(f)) if (!(k in DEFAULT_FILTERS)) delete f[k];  // removed filters (type, MR, …)
  return f;
}

function saveFilters() {
  const diff = {};
  for (const [k, v] of Object.entries(F)) {
    if (JSON.stringify(v) !== JSON.stringify(DEFAULT_FILTERS[k])) diff[k] = v;
  }
  try { localStorage.setItem("wf.filters", JSON.stringify(F)); } catch {}
  const hash = Object.keys(diff).length ? "#" + encodeURIComponent(JSON.stringify(diff)) : " ";
  history.replaceState(null, "", hash === " " ? location.pathname : hash);
}

function matches(i) {
  if (F.status.length && !F.status.includes(i.inv.status)) return false;
  if (F.category && i.category !== F.category) return false;
  if (F.prime && i._variant !== F.prime) return false;
  if (F.wish === "any" && !wished(i)) return false;
  if (F.wish && F.wish !== "any" && prio(i) < +F.wish) return false;
  if (F.tier === "planned") { if (!itemPlanned(i)) return false; }
  else if (F.tier && itemTier(i) < +F.tier) return false;
  if (F.q) {
    const terms = F.q.toLowerCase().split(/\s+/).filter(Boolean);
    const hay = i._search.name + (F.qMat ? " | " + i._search.mat : "") + (F.qLoc ? " | " + i._search.loc : "");
    if (!terms.every((t) => hay.includes(t))) return false;
  }
  return true;
}

const SORTS = {
  name: (a, b) => a.key.localeCompare(b.key),
  mr: (a, b) => b.mr - a.mr || SORTS.name(a, b),
  category: (a, b) => (a.category || "").localeCompare(b.category || "") || (a.type || "").localeCompare(b.type || "") || SORTS.name(a, b),
  released: (a, b) => (b.released || "").localeCompare(a.released || "") || SORTS.name(a, b),
  status: (a, b) => STATUS_ORDER.indexOf(a.inv.status) - STATUS_ORDER.indexOf(b.inv.status) || SORTS.name(a, b),
  priority: (a, b) => (prio(b) - prio(a)) || SORTS.status(a, b) || SORTS.name(a, b),
};

/* ------------------------------------------------------------------ *
 * Rendering
 * ------------------------------------------------------------------ */
function renderAll() {
  syncControls();
  renderHeader();
  renderPage();
  renderChips();
  if (F.page === "sets") renderSets();
  else renderGrid();
  if (!$("#statsPanel").hidden) renderStats();
}

function counts(list) {
  const c = { done: 0, unfinished: 0, not_owned: 0, unknown: 0 };
  for (const i of list) c[i.inv.status]++;
  return c;
}

function renderHeader() {
  const c = counts(ITEMS);
  const total = ITEMS.length || 1;
  $("#progressText").innerHTML = `<b>${c.done}</b> / ${ITEMS.length} done · ${c.unfinished} unfinished · ${c.not_owned} not owned` + (c.unknown ? ` · ${c.unknown} unknown` : "");
  $("#progressPct").textContent = ITEMS.length ? Math.round((c.done / total) * 100) + "%" : "";
  $("#barDone").style.width = (c.done / total) * 100 + "%";
  $("#barUnfinished").style.width = (c.unfinished / total) * 100 + "%";
  const age = META.fetched_at ? `data updated ${timeAgo(META.fetched_at)}` : "no item data cached";
  $("#dataAge").textContent = age;
  $("#dataAge").title = META.commit ? `WFCD/warframe-items @ ${META.commit.slice(0, 10)}` : "";
}

function timeAgo(iso) {
  const s = (Date.now() - new Date(iso).getTime()) / 1000;
  if (s < 90) return "just now";
  if (s < 5400) return Math.round(s / 60) + " min ago";
  if (s < 129600) return Math.round(s / 3600) + " h ago";
  return Math.round(s / 86400) + " days ago";
}

function renderChips() {
  const base = ITEMS.filter((i) => { const s = F.status; F.status = []; const m = matches(i); F.status = s; return m; });
  const c = counts(base);
  $("#statusChips").innerHTML = STATUS_ORDER.map((s) => `
    <button class="chip ${STATUS[s].cls} ${F.status.includes(s) ? "on" : ""}" data-status="${s}">
      <span class="dot" style="background:var(--c)"></span>${STATUS[s].label}<span class="n">${c[s]}</span>
    </button>`).join("");
}

function cardHTML(i) {
  const st = i.inv.status;
  const pic = i.image
    ? `<img loading="lazy" src="${imgUrl(i.image)}" alt="">`
    : `<span class="ph">${esc(i.name.split(/\s+/).map((w) => w[0]).join("").slice(0, 3))}</span>`;
  const tier = itemTier(i);
  const planned = itemPlanned(i) ? plannedBadge : "";
  const extras = planned + (tier ? tierBadge(tier) : planned ? "" : hasBuildStuff(i) ? `<span class="tag" title="Has notes / builds">✎</span>` : "");
  return `
  <article class="card ${st} ${STATUS[st].cls}" tabindex="0" data-key="${esc(i.key)}">
    ${wished(i) ? `<span class="star ${PRIO[prio(i)].cls}" title="${PRIO[prio(i)].label}">★${PRIO[prio(i)].short ? `<b>${PRIO[prio(i)].short}</b>` : ""}</span>` : ""}
    <div class="icons">${i.vaulted && st === "not_owned" ? `<span class="tag vaulted">Vaulted</span>` : ""}${extras}</div>
    <div class="pic">${pic}</div>
    <div class="meta">
      <div class="name">${esc(i.name)}</div>
      <div class="sub">${esc(i.type || i.category || "")}${i.mr ? ` · MR ${i.mr}` : ""}</div>
      <div class="foot"><span class="status ${STATUS[st].cls}" data-menu="${esc(i.key)}" title="Change status">${STATUS[st].label}</span></div>
    </div>
    <div class="bar-bottom"></div>
  </article>`;
}

function renderGrid() {
  const list = ITEMS.filter(matches).sort(SORTS[F.sort] || SORTS.name);
  const grid = $("#grid");
  grid.classList.toggle("list", F.view === "list");
  grid.innerHTML = list.map(cardHTML).join("");
  $("#empty").hidden = list.length > 0 || !ITEMS.length;
  $("#resultCount").textContent = `${list.length} of ${ITEMS.length} items`;
}

function renderStats() {
  const cats = {};
  for (const i of ITEMS) (cats[i.category] ||= []).push(i);
  $("#statsPanel").innerHTML = Object.entries(cats)
    .sort((a, b) => b[1].length - a[1].length)
    .map(([cat, list]) => {
      const c = counts(list);
      const pct = (n) => (n / list.length) * 100 + "%";
      return `<button class="stat" data-cat="${esc(cat)}">
        <div class="row"><span>${esc(cat)}</span><span>${c.done}/${list.length}</span></div>
        <div class="progress"><div class="bar done" style="width:${pct(c.done)}"></div><div class="bar unfinished" style="width:${pct(c.unfinished)}"></div></div>
      </button>`;
    }).join("");
}

function fillSelects() {
  const cats = [...new Set(ITEMS.map((i) => i.category).filter(Boolean))].sort();
  $("#fCategory").innerHTML = `<option value="">All categories</option>` + cats.map((c) => `<option>${esc(c)}</option>`).join("");
}

function syncControls() {
  $("#q").value = F.q;
  $("#qLoc").checked = F.qLoc;
  $("#qMat").checked = F.qMat;
  $("#fCategory").value = F.category;
  $("#fPrime").value = F.prime;
  $("#fWish").value = F.wish;
  $("#fTier").value = String(F.tier || 0);
  $("#sort").value = F.sort;
  $("#viewGrid").classList.toggle("on", F.view === "grid");
  $("#viewList").classList.toggle("on", F.view === "list");
}

function updateCard(item) {
  const el = $(`.card[data-key="${CSS.escape(item.key)}"]`);
  if (el) {
    if (matches(item)) el.outerHTML = cardHTML(item);
    else el.remove();
  }
  renderHeader();
  renderChips();
  if (!$("#statsPanel").hidden) renderStats();
  if (F.page === "sets") renderSets();
}

/* ------------------------------------------------------------------ *
 * Prime sets page (data from prime_scanner.py)
 * ------------------------------------------------------------------ */
const partKey = (i, c) => `${i.name} ${c.name}`.toUpperCase();

function primeSets() {
  const owned = PRIME?.parts || {};
  const out = [];
  for (const i of ITEMS) {
    if (!i.prime) continue;
    const parts = (i.components || []).filter((c) => c.kind === "part");
    if (!parts.length) continue;
    const rows = parts.map((c) => ({ c, need: c.count || 1, have: owned[partKey(i, c)] || 0 }));
    if (!rows.some((r) => r.have)) continue;
    const sets = Math.min(...rows.map((r) => Math.floor(r.have / r.need)));
    for (const r of rows) r.spare = Math.max(0, r.have - r.need * Math.max(sets, 1));
    const missing = rows.filter((r) => r.have < r.need);
    out.push({
      i, rows, sets,
      missDucats: missing.reduce((s, r) => s + (r.c.ducats || 0) * (r.need - r.have), 0),
      // every missing part drops from at least one relic that isn't vaulted
      farmable: missing.length > 0 && missing.every((r) => (r.c.drops || []).some((d) => d.relicVaulted === false)),
      have: rows.reduce((s, r) => s + Math.min(r.have, r.need), 0),
      need: rows.reduce((s, r) => s + r.need, 0),
      items: (i.components || []).filter((c) => c.kind === "item"),
    });
  }
  return out;
}

function renderPage() {
  const sets = F.page === "sets";
  document.body.dataset.page = F.page;
  $("#brandTitle").textContent = sets ? "Prime Sets" : "Arsenal";
  $("#brandSwitch").title = sets ? "Back to the Arsenal" : "Switch to Prime Sets";
  for (const el of [$("#statusChips"), $(".filters"), $(".view-row"), $("#grid")]) el.hidden = sets;
  $("#sets").hidden = !sets;
  if (sets) $("#empty").hidden = true;
}

function renderSets() {
  const el = $("#sets");
  if (!PRIME) {
    el.innerHTML = `<div class="empty">No prime parts scan yet.<br>Open <b>Inventory → Prime Parts</b> in Warframe and run <code>python prime_scanner.py</code>, then reload this page.</div>`;
    return;
  }
  const all = primeSets();
  const terms = F.q.toLowerCase().split(/\s+/).filter(Boolean);
  const list = all.filter((s) => {
    if (F.setsHideUnowned && s.i.inv.status === "not_owned") return false;
    if (F.setsShow === "complete" && !s.sets) return false;
    if (F.setsShow === "partial" && s.sets) return false;
    if (F.setsFarm && !s.farmable) return false;
    return terms.every((t) => s.i._search.name.includes(t));
  }).sort((a, b) => (F.setsSort === "missing"
    ? !!a.sets - !!b.sets || a.missDucats - b.missDucats   // unfinished first, cheapest to finish on top
    : b.sets - a.sets) || b.have / b.need - a.have / a.need || a.i.name.localeCompare(b.i.name));

  const complete = all.filter((s) => s.sets).length;
  const nParts = Object.values(PRIME.parts).reduce((a, b) => a + b, 0);
  let ducats = 0, spareDucats = 0;
  for (const s of all) for (const r of s.rows) { ducats += (r.c.ducats || 0) * r.have; spareDucats += (r.c.ducats || 0) * r.spare; }
  const seg = (v, label) => `<button class="${F.setsShow === v ? "on" : ""}" data-sets-show="${v}">${label}</button>`;
  const segM = (v, label) => `<button class="${F.setsMode === v ? "on" : ""}" data-sets-mode="${v}">${label}</button>`;
  const segS = (v, label) => `<button class="${F.partsSort === v ? "on" : ""}" data-parts-sort="${v}">${label}</button>`;
  const segO = (v, label, title) => `<button class="${F.setsSort === v ? "on" : ""}" data-sets-sort="${v}" title="${title}">${label}</button>`;
  const partsMode = F.setsMode === "parts";
  const plist = partsMode ? partList(all, terms) : [];

  el.innerHTML = `
    <div class="sets-bar">
      <div class="sets-summary">
        <span><b>${complete}</b> complete ${complete === 1 ? "set" : "sets"}</span>
        <span><b>${all.length - complete}</b> partial</span>
        <span><b>${nParts}</b> parts</span>
        <span title="Ducat value of all scanned parts · of parts beyond what your sets need"><b>${fmt(ducats)}</b> ducats · <b>${fmt(spareDucats)}</b> in spares</span>
        <span class="muted">scanned ${timeAgo(PRIME.scanned_at)}</span>
      </div>
      <div class="sets-controls">
        <div class="seg" role="group" aria-label="View">${segM("sets", "Sets")}${segM("parts", "Parts")}</div>
        ${partsMode
          ? `<div class="seg" role="group" aria-label="Sort by">${segS("each", "Ducats each")}${segS("total", "Total ducats")}</div>
             <label class="toggle" title="Only parts you have more of than one set needs"><input type="checkbox" id="partsSpare" ${F.partsSpare ? "checked" : ""}> spares only</label>`
          : `<div class="seg" role="group" aria-label="Show">${seg("all", "All")}${seg("complete", "Complete")}${seg("partial", "Partial")}</div>
             <div class="seg" role="group" aria-label="Sort by">${segO("progress", "Most complete", "Full sets first, then by share of parts owned")}${segO("missing", "Ducats missing", "Unfinished sets first, lowest ducat value of missing parts on top")}</div>
             <label class="toggle" title="Only unfinished sets where every missing part drops from an unvaulted relic"><input type="checkbox" id="setsFarm" ${F.setsFarm ? "checked" : ""}> farmable now</label>`}
        <label class="toggle" title="Hide items marked Not owned"><input type="checkbox" id="setsHideUnowned" ${F.setsHideUnowned ? "checked" : ""}> hide unowned items</label>
        <span class="count">${partsMode ? `${plist.length} parts` : `${list.length} of ${all.length}`}</span>
      </div>
    </div>
    ${partsMode
      ? (plist.length ? partTable(plist) : `<div class="empty">No parts match.</div>`)
      : (list.length ? `<div class="set-list">${list.map(setRow).join("")}</div>` : `<div class="empty">No sets match.</div>`)}
    ${PRIME.unmatched?.length ? `<details class="unmatched"><summary>${PRIME.unmatched.length} label(s) the scanner couldn't read</summary><ul>${PRIME.unmatched.map((u) => `<li>${esc(u)}</li>`).join("")}</ul></details>` : ""}`;
}

// every owned part on its own, for selling: highest ducats first
function partList(all, terms) {
  const out = [];
  for (const s of all) {
    if (F.setsHideUnowned && s.i.inv.status === "not_owned") continue;
    for (const r of s.rows) {
      if (!r.have || (F.partsSpare && !r.spare)) continue;
      const hay = `${s.i._search.name} ${r.c.name.toLowerCase()}`;
      if (!terms.every((t) => hay.includes(t))) continue;
      const each = r.c.ducats || 0;
      // spares only: the total covers just the spare copies
      out.push({ s, r, each, total: each * (F.partsSpare ? r.spare : r.have) });
    }
  }
  const by = F.partsSort === "total" ? (a, b) => b.total - a.total || b.each - a.each : (a, b) => b.each - a.each || b.total - a.total;
  return out.sort((a, b) => by(a, b) || a.s.i.name.localeCompare(b.s.i.name) || a.r.c.name.localeCompare(b.r.c.name));
}

function partTable(list) {
  return `
  <table class="ptable">
    <thead><tr>
      <th></th><th>Part</th><th>Status</th><th class="num">Owned</th><th class="num" title="Beyond what one set needs">Spare</th>
      <th class="num">Ducats</th><th class="num">Total</th><th></th>
    </tr></thead>
    <tbody>${list.map(({ s, r, each, total }) => {
      const st = STATUS[s.i.inv.status];
      return `<tr class="${s.sets ? "in-set" : ""}">
        <td class="pic" data-open="${esc(s.i.key)}">${s.i.image ? `<img loading="lazy" src="${imgUrl(s.i.image)}" alt="">` : ""}</td>
        <td><a class="name" data-open="${esc(s.i.key)}">${esc(s.i.name)}</a> <span class="pname">${esc(r.c.name)}</span>${s.sets ? ` <span class="tag set-ok" title="Part of a full set you own">set</span>` : ""}</td>
        <td><span class="status ${st.cls}">${st.label}</span></td>
        <td class="num">${r.have}${r.need > 1 ? `<span class="muted"> / ${r.need} per set</span>` : ""}</td>
        <td class="num">${r.spare || ""}</td>
        <td class="num duc">${each || "–"}</td>
        <td class="num">${total ? fmt(total) : "–"}</td>
        <td><button class="pminus" data-part-dec="${esc(partKey(s.i, r.c))}" title="Remove one (sold / used)" aria-label="Remove one ${esc(s.i.name)} ${esc(r.c.name)}">−</button></td>
      </tr>`;
    }).join("")}</tbody>
  </table>`;
}

function setRow(s) {
  const { i } = s;
  const st = STATUS[i.inv.status];
  const pic = i.image ? `<img loading="lazy" src="${imgUrl(i.image)}" alt="">` : "";
  const parts = s.rows.map((r) => `
    <span class="pchip ${r.have >= r.need ? "have" : r.have ? "some" : "miss"}" title="${r.c.ducats ? `${r.c.ducats} ducats each` : ""}">
      ${esc(r.c.name)} <b>${r.have}/${r.need}</b>${r.spare ? `<i>+${r.spare} spare</i>` : ""}
      ${r.have ? `<button class="pminus" data-part-dec="${esc(partKey(i, r.c))}" title="Remove one ${esc(r.c.name)} (sold / used)" aria-label="Remove one ${esc(r.c.name)}">−</button>` : ""}
    </span>`).join("");
  const needs = s.items.map((c) => {
    const it = BY_KEY.get(c.itemKey);
    return `<span class="pchip req" ${it ? `data-open="${esc(it.key)}"` : ""} title="Also needs this weapon">needs ${c.count > 1 ? `${c.count}× ` : ""}${esc(c.name)}${it ? ` <span class="status ${STATUS[it.inv.status].cls}">${STATUS[it.inv.status].label}</span>` : ""}</span>`;
  }).join("");
  return `
  <div class="set-row ${s.sets ? "complete" : ""}">
    <div class="pic" data-open="${esc(i.key)}">${pic}</div>
    <div class="set-body">
      <div class="set-head">
        <a class="name" data-open="${esc(i.key)}">${esc(i.name)}</a>
        <span class="status ${st.cls}">${st.label}</span>
        ${s.sets ? `<span class="tag set-ok">Full set${s.sets > 1 ? ` ×${s.sets}` : ""}</span>` : `<span class="tag">${s.have}/${s.need} parts</span><span class="tag" title="Ducat value of the missing parts">${fmt(s.missDucats)} ducats missing</span>`}
        <span class="cat">${esc(i.category)}</span>
        ${s.sets ? `<button class="btn small" data-set-remove="${esc(i.key)}" title="Remove one full set of parts (sold / built)">Remove set</button>` : ""}
      </div>
      <div class="pchips">${parts}${needs}</div>
    </div>
  </div>`;
}

/* ------------------------------------------------------------------ *
 * Drawer
 * ------------------------------------------------------------------ */
function openDrawer(key) {
  if (key !== openKey) {
    farmOpen = false;
    openBuilds.clear();
    const bs = BY_KEY.get(key)?.inv.builds || [];
    activeBuild = bs.length === 1 ? bs[0].id : null;
    if (bs.length === 1) openBuilds.add(bs[0].id);
  }
  openKey = key;
  renderDrawer();
  $("#drawer").classList.add("open");
  $("#drawer").setAttribute("aria-hidden", "false");
  $("#scrim").hidden = false;
  $("#drawer").scrollTop = 0;
}

function closeDrawer() {
  openKey = null;
  $("#drawer").classList.remove("open");
  $("#drawer").setAttribute("aria-hidden", "true");
  $("#scrim").hidden = true;
}

function dropList(drops, id) {
  if (!drops?.length) return "";
  const LIMIT = 4;
  const row = (d) => `<li><span class="loc">${esc(d.location)}${d.relicVaulted === true ? ` <span class="tag vaulted">Vaulted</span>` : ""}</span>
      <span class="ch">${d.chance != null ? d.chance + "%" : ""}</span>
      ${d.rarity ? `<span class="rarity r-${esc(d.rarity.toLowerCase().replace(/\s+/g, "-"))}">${esc(d.rarity)}</span>` : ""}</li>`;
  const head = drops.slice(0, LIMIT).map(row).join("");
  const rest = drops.length > LIMIT
    ? `<li class="more"><button data-more="${esc(id)}">Show all ${drops.length} locations</button></li>
       <template data-rest="${esc(id)}">${drops.slice(LIMIT).map(row).join("")}</template>` : "";
  return `<ul class="drops">${head}${rest}</ul>`;
}

function renderDrawer() {
  const i = BY_KEY.get(openKey);
  if (!i) return closeDrawer();
  // keep unsaved typing when the drawer re-renders (pending debounced save still runs)
  const ta = $("#notes");
  if (ta && ta.dataset.key === openKey) i.inv.notes = ta.value;
  const inv = i.inv;
  const tags = [
    i.category && `<span class="tag">${esc(i.category)}</span>`,
    i.type && i.type !== i.category && `<span class="tag">${esc(i.type)}</span>`,
    i.mr ? `<span class="tag mr">MR ${i.mr}</span>` : "",
    i.prime ? `<span class="tag prime">Prime</span>` : "",
    i.vaulted ? `<span class="tag vaulted">Vaulted</span>` : "",
    i.custom ? `<span class="tag">no data</span>` : "",
  ].filter(Boolean).join("");
  const parts = (i.components || []).filter((c) => c.kind !== "resource");
  const resources = (i.components || []).filter((c) => c.kind === "resource");
  const have = parts.filter((c) => partOwned(inv, c) >= (c.count || 1)).length;

  const stats = [
    ["Market", i.marketCost != null ? `${fmt(i.marketCost)} plat` : null],
    ["Blueprint (market)", i.bpCost != null ? `${fmt(i.bpCost)} cr` : null],
    ["Build cost", i.buildPrice != null ? `${fmt(i.buildPrice)} cr` : null],
    ["Build time", i.buildTime ? fmtDuration(i.buildTime) : null],
    ["Released", i.released],
    ["Tradable", i.tradable == null ? null : i.tradable ? "Yes" : "No"],
  ].filter(([, v]) => v != null);

  const done = inv.status === "done";
  const acquisition = `
    ${stats.length ? `<div class="section"><h3>Acquisition</h3><dl class="kv">${stats.map(([k, v]) => `<div><dt>${k}</dt><dd>${esc(v)}</dd></div>`).join("")}</dl></div>` : ""}

    ${parts.length ? `<div class="section">
      <h3>Components <span class="hint">${have}/${parts.length} owned</span></h3>
      ${parts.map((c) => {
        const n = partOwned(inv, c), multi = c.count > 1;
        const head = multi ? "div" : "label";
        return `
        <div class="comp ${n >= c.count ? "have" : n ? "partial" : ""}">
          <${head} class="comp-head">
            ${multi
              ? `<span class="multi" title="Tick each copy you own">${Array.from({ length: c.count }, (_, k) =>
                  `<input type="checkbox" data-part="${esc(c.id)}" data-copy="${k + 1}" aria-label="${esc(c.name)} ${k + 1} of ${c.count}" ${k < n ? "checked" : ""}>`).join("")}</span>`
              : `<input type="checkbox" data-part="${esc(c.id)}" ${n ? "checked" : ""}>`}
            <span class="cname">${esc(c.name)}</span>${multi ? `<span class="cnt">${n}/${c.count}</span>` : ""}
            <span class="right">
              ${c.kind === "item" && BY_KEY.has(c.itemKey) ? `<a class="itemlink" data-open="${esc(c.itemKey)}">open ↗</a> <span class="status ${STATUS[BY_KEY.get(c.itemKey).inv.status].cls}">${STATUS[BY_KEY.get(c.itemKey).inv.status].label}</span>` : ""}
              ${c.ducats ? `<span class="tag" title="Ducats">${c.ducats} ducats</span>` : ""}
              ${c.kind === "part" && !c.drops.length && c.name === "Blueprint" && i.bpCost ? `<span class="tag">market</span>` : ""}
            </span>
          </${head}>
          ${dropList(c.drops, c.id)}
        </div>`;
      }).join("")}
    </div>` : ""}

    ${resources.length ? `<div class="section"><h3>Resources</h3><div class="resources">
      ${resources.map((c) => `<label class="res"><input type="checkbox" data-part="${esc(c.id)}" ${inv.parts[c.id] ? "checked" : ""}>${esc(c.name)} <span class="cnt">×${fmt(c.count)}</span></label>`).join("")}
    </div></div>` : ""}

    ${i.drops?.length ? `<div class="section"><h3>Drops</h3><div class="comp">${dropList(i.drops, "__item")}</div></div>` : ""}`;

  const notes = `
    <div class="section">
      <h3>Notes <span class="saved" id="notesSaved"></span></h3>
      <textarea id="notes" data-key="${esc(i.key)}" placeholder="${done ? "Mods, forma, riven, how you play it…" : "Anything you want to remember…"}">${esc(inv.notes)}</textarea>
    </div>`;

  const builds = buildsSection(i);

  // Finished items: builds first, farming info tucked away. Wishlist only makes sense while unfinished.
  const hasAcq = acquisition.trim().length > 0;
  $("#drawerBody").innerHTML = `
    <button class="close" data-close title="Close (Esc)">×</button>
    <div class="d-head">
      <div class="pic">${i.image ? `<img src="${imgUrl(i.image)}" alt="">` : ""}</div>
      <div>
        <h2>${esc(i.name)}</h2>
        <div class="tags">${tags}</div>
        ${i.wiki ? `<a href="${esc(i.wiki)}" target="_blank" rel="noopener">Open wiki ↗</a>` : ""}
      </div>
    </div>
    ${i.description ? `<p class="desc">${esc(i.description)}</p>` : ""}

    <div class="section">
      <h3>Status</h3>
      <div class="statusbar">
        ${STATUS_ORDER.map((s) => `<button class="opt ${STATUS[s].cls} ${inv.status === s ? "on" : ""}" data-set-status="${s}">${STATUS[s].label}</button>`).join("")}
        ${done ? "" : `<span class="spacer"></span>
        <div class="want" role="group" aria-label="Wishlist">
          <button class="${!inv.wishlist ? "on" : ""}" data-want="-1" title="Not on wishlist">Not wanted</button>
          ${PRIO.map((p, n) => `<button class="${p.cls} ${inv.wishlist && (inv.priority || 0) === n ? "on" : ""}" data-want="${n}">${n ? p.short : "★"}</button>`).join("")}
        </div>`}
      </div>
    </div>
    ${done
      ? `${builds}${notes}${hasAcq ? `<details class="farm" ${farmOpen ? "open" : ""}><summary>Components &amp; drop locations</summary>${acquisition}</details>` : ""}`
      : `${acquisition}${notes}${builds}`}`;
}

let farmOpen = false; // remembers whether "Components & drop locations" was expanded

function fmtDuration(sec) {
  const h = Math.floor(sec / 3600), m = Math.round((sec % 3600) / 60);
  if (h >= 24 && h % 24 === 0) return `${h / 24} day${h > 24 ? "s" : ""}`;
  return h ? `${h} h${m ? ` ${m} min` : ""}` : `${m} min`;
}

/* ------------------------------------------------------------------ *
 * Builds
 * ------------------------------------------------------------------ */
const openBuilds = new Set();   // expanded build ids
let activeBuild = null;         // target for pasted screenshots
const notesDrafts = new Map();  // build id -> unsaved notes text

const shotUrl = (s) => API_BASE + "/uploads/" + s.split("/").map(encodeURIComponent).join("/");
const buildApi = (key, id) => api(key) + "/builds/" + encodeURIComponent(id);

function findBuild(key, id) {
  return BY_KEY.get(key)?.inv.builds.find((b) => b.id === id);
}

function allBuildOptions(exceptId) {
  const out = [];
  const seen = new Set();
  for (const it of ITEMS) for (const b of it.inv.builds) {
    if (b.id === exceptId) continue;
    let label = `${it.name} — ${b.name}`;
    if (seen.has(label)) label += ` (${b.id})`;
    seen.add(label);
    out.push({ label, key: it.key, build: b.id });
  }
  return out.sort((x, y) => x.label.localeCompare(y.label));
}

function backlinks(key, id) {
  const out = [];
  for (const it of ITEMS) for (const b of it.inv.builds) {
    if ((b.linked || []).some((l) => l.key === key && l.build === id)) out.push({ key: it.key, build: b.id });
  }
  return out;
}

function buildChip(ref, removable) {
  const it = BY_KEY.get(ref.key);
  const b = it && findBuild(ref.key, ref.build);
  const label = b ? `${esc(it.name)} · ${esc(b.name)}` : `${esc(it?.name || ref.key)} · <i>deleted build</i>`;
  const tags = b ? tierBadge(buildTier(b)) : "";
  return `<span class="bchip">
    ${it?.image ? `<img src="${imgUrl(it.image)}" alt="">` : ""}
    <a data-goto-build="${esc(ref.key)}|${esc(ref.build)}">${label}</a>${tags}
    ${removable ? `<button data-unlink="${esc(ref.key)}|${esc(ref.build)}" title="Remove link">×</button>` : ""}
  </span>`;
}

function buildsSection(i) {
  const builds = i.inv.builds;
  return `
    <div class="section builds">
      <h3>Builds <span class="hint">${builds.length || ""}</span><button class="tt bt-planned solo add-build ${i.inv.planned ? "on top" : ""}" data-planned aria-pressed="${!!i.inv.planned}" title="Mark this item as one you want to build later">Planned</button><button class="btn small" data-add-build>+ New build</button></h3>
      ${builds.length ? "" : `<div class="muted-box">No builds yet — add one to store links, screenshots and notes.</div>`}
      ${builds.map((b) => buildCard(i, b)).join("")}
    </div>`;
}

const plural = (n, w) => `${n} ${w}${n === 1 ? "" : "s"}`;
function buildCard(i, b) {
  const open = openBuilds.has(b.id);
  const tier = buildTier(b);
  const back = backlinks(i.key, b.id);
  const opts = open ? allBuildOptions(b.id) : [];
  return `
  <div class="build ${open ? "open" : ""} ${activeBuild === b.id ? "active" : ""}" data-build="${esc(b.id)}">
    <button class="build-head" data-build-toggle>
      <span class="chev">▸</span>
      <span class="bname">${esc(b.name)}</span>
      ${tierBadge(tier)}
      <span class="bmeta">${[
        b.screenshots.length && plural(b.screenshots.length, "screenshot"),
        b.links.length && plural(b.links.length, "link"),
        (b.linked.length + back.length) && `${b.linked.length + back.length} linked`,
      ].filter(Boolean).join(" · ")}</span>
    </button>
    ${open ? `
    <div class="build-body">
      <div class="build-row">
        <input type="text" class="build-name" data-build-name value="${esc(b.name)}" aria-label="Build name" maxlength="100">
        <button class="btn small danger" data-build-del>Delete build</button>
      </div>
      <div class="tag-toggles" role="group" aria-label="Viable for">
        <span class="lbl">Viable for</span>
        <div class="tiers">
          <button class="tt ${tier === 0 ? "on none" : ""}" data-build-tier="0">—</button>
          ${BUILD_TAGS.map((t, n) => `<button class="tt bt-${t.id} ${tier > n ? "on" : ""} ${tier === n + 1 ? "top" : ""}" data-build-tier="${n + 1}" title="${BUILD_TAGS.slice(0, n + 1).map((x) => x.label).join(" + ")}">${t.label}</button>`).join("")}
        </div>
      </div>
      <div class="shots">
        ${b.screenshots.map((sh) => `<div class="shot"><img src="${shotUrl(sh)}" data-zoom alt="" title="Click to view full size"><button data-del-shot="${esc(sh)}" title="Delete screenshot">Delete</button></div>`).join("")}
        <label class="dropzone" data-dropzone>
          <input type="file" accept="image/png,image/jpeg,image/webp,image/gif" multiple hidden data-shot-input>
          <span>Add screenshot — click, drop or paste (Ctrl+V)</span>
        </label>
      </div>
      <textarea data-build-notes placeholder="Build notes: mods, forma, arcanes, playstyle…">${esc(notesDrafts.get(b.id) ?? b.notes)}</textarea>

      <div class="sub-h">Links</div>
      <div class="links">
        ${b.links.map((l, n) => `<div class="link"><a href="${esc(l.url)}" target="_blank" rel="noopener" title="${esc(l.url)}">${esc(l.label || l.url)}</a><button class="btn small danger" data-del-link="${n}">Remove</button></div>`).join("")}
      </div>
      <form class="link-form" data-link-form>
        <input type="text" name="label" placeholder="Label (e.g. Overframe)">
        <input type="url" name="url" placeholder="https://…" required>
        <button class="btn small">Add link</button>
      </form>

      <div class="sub-h">Linked builds</div>
      <div class="bchips">
        ${b.linked.map((l) => buildChip(l, true)).join("") || `<span class="muted">None yet.</span>`}
      </div>
      <div class="link-build">
        <input type="text" list="dl-${esc(b.id)}" data-link-build placeholder="${opts.length ? "Link a build from another item… (type to search)" : "No other builds exist yet"}" ${opts.length ? "" : "disabled"}>
        <datalist id="dl-${esc(b.id)}">${opts.map((o) => `<option value="${esc(o.label)}"></option>`).join("")}</datalist>
      </div>
      ${back.length ? `<div class="sub-h">Linked from</div><div class="bchips">${back.map((l) => buildChip(l, false)).join("")}</div>` : ""}

    </div>` : ""}
  </div>`;
}

// send the whole builds list; keep any notes typed while the request was in flight
async function saveBuilds(key, builds, { rerender = true } = {}) {
  const sent = new Map(builds.map((b) => [b.id, b.notes]));
  try {
    const item = await patch(key, { builds });
    for (const b of item.inv.builds) {
      const d = notesDrafts.get(b.id);
      if (d !== undefined) {
        if (d === sent.get(b.id)) notesDrafts.delete(b.id);
        else b.notes = d;
      }
    }
    updateCard(item);
    if (rerender && openKey === key) renderDrawer();
    return item;
  } catch (e) { toast("Saving build failed: " + esc(e.message), true); }
}

function editBuild(key, id, fn, opts) {
  const builds = structuredClone(BY_KEY.get(key).inv.builds);
  const b = builds.find((x) => x.id === id);
  if (!b) return;
  fn(b, builds);
  return saveBuilds(key, builds, opts);
}

async function addBuild(key) {
  const builds = structuredClone(BY_KEY.get(key).inv.builds);
  builds.push({ name: `Build ${builds.length + 1}`, notes: "", tags: {}, links: [], screenshots: [], linked: [] });
  openBuilds.clear();
  const item = await saveBuilds(key, builds, { rerender: false });
  if (!item) return;
  const nb = item.inv.builds[item.inv.builds.length - 1];
  openBuilds.add(nb.id);
  activeBuild = nb.id;
  renderDrawer();
  $(`.build[data-build="${CSS.escape(nb.id)}"] [data-build-name]`)?.select();
}

let buildNotesTimer = null;
function scheduleBuildNotes(key, id, text) {
  notesDrafts.set(id, text);
  clearTimeout(buildNotesTimer);
  buildNotesTimer = setTimeout(() => {
    const builds = structuredClone(BY_KEY.get(key).inv.builds);
    for (const b of builds) if (notesDrafts.has(b.id)) b.notes = notesDrafts.get(b.id);
    saveBuilds(key, builds, { rerender: false });
  }, 600);
}

function gotoBuild(key, id) {
  if (openKey !== key) openDrawer(key);
  openBuilds.add(id);
  activeBuild = id;
  renderDrawer();
  $(`.build[data-build="${CSS.escape(id)}"]`)?.scrollIntoView({ block: "start", behavior: "smooth" });
}

async function setStatus(key, status) {
  try {
    const item = await patch(key, { status });
    updateCard(item);
    if (openKey === key) renderDrawer();
  } catch (e) { toast("Saving failed: " + esc(e.message), true); }
}

async function uploadShots(files, buildId) {
  const key = openKey;
  for (const f of files) {
    if (!f.type.startsWith("image/")) continue;
    try {
      const res = await fetchJSON(buildApi(key, buildId) + "/screenshots", { method: "POST", headers: { "Content-Type": f.type }, body: f });
      BY_KEY.get(key).inv = { ...blankEntry(), ...res.entry };
    } catch (e) { toast("Upload failed: " + esc(e.message), true); }
  }
  if (openKey === key) renderDrawer();
  updateCard(BY_KEY.get(key));
}

let notesTimer = null;
function scheduleNotesSave(key, text) {
  clearTimeout(notesTimer);
  $("#notesSaved").textContent = "editing…";
  notesTimer = setTimeout(async () => {
    try {
      const item = await patch(key, { notes: text });
      if ($("#notesSaved") && openKey === key) $("#notesSaved").textContent = "saved";
      updateCard(item);
    } catch (e) { toast("Saving notes failed: " + esc(e.message), true); }
  }, 600);
}

/* ------------------------------------------------------------------ *
 * Status quick menu
 * ------------------------------------------------------------------ */
function showStatusMenu(key, anchor) {
  const m = $("#statusMenu");
  m.innerHTML = STATUS_ORDER.map((s) => `<button class="${STATUS[s].cls}" data-menu-set="${s}" data-key="${esc(key)}">${STATUS[s].label}</button>`).join("");
  m.hidden = false;
  const r = anchor.getBoundingClientRect();
  const top = Math.min(r.bottom + 4, innerHeight - m.offsetHeight - 8);
  m.style.top = top + "px";
  m.style.left = Math.min(r.left, innerWidth - m.offsetWidth - 8) + "px";
}

/* ------------------------------------------------------------------ *
 * Toasts / refresh / import
 * ------------------------------------------------------------------ */
function toast(html, err = false, ms = 5000) {
  const el = document.createElement("div");
  el.className = "toast" + (err ? " err" : "");
  el.innerHTML = html;
  $("#toasts").append(el);
  if (ms) setTimeout(() => el.remove(), ms);
  return el;
}

let refreshToast = null;
async function pollRefresh() {
  $("#btnRefresh").disabled = true;
  refreshToast ||= toast("", false, 0);
  try {
    const p = await fetchJSON("/api/refresh");
    const pct = p.total ? Math.round((p.done / p.total) * 100) : 0;
    refreshToast.innerHTML = `<b>Refreshing data</b> — ${esc(p.step)}${p.total ? ` (${p.done}/${p.total})` : ""}<div class="pbar"><div style="width:${pct}%"></div></div>`;
    if (p.running) return setTimeout(pollRefresh, 800);
    refreshToast.remove();
    refreshToast = null;
    $("#btnRefresh").disabled = false;
    if (p.step === "Failed") toast("Refresh failed: " + esc(p.message), true, 10000);
    else toast(`Data refreshed — ${esc(p.message)}`);
    await load();
  } catch (e) {
    setTimeout(pollRefresh, 2000);
  }
}

async function startRefresh() {
  try {
    await fetchJSON("/api/refresh", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" });
    pollRefresh();
  } catch (e) { toast("Could not start refresh: " + esc(e.message), true); }
}

async function importScan() {
  const btn = $("#btnImport");
  btn.disabled = true;
  try {
    const r = await fetchJSON("/api/import-scan", { method: "POST" });
    const c = r.counts;
    const changed = r.changed.length
      ? `<details><summary>${r.changed.length} status change(s)</summary><ul>${r.changed.map((x) => `<li>${esc(x.key)}: ${STATUS[x.from]?.label || x.from} → ${STATUS[x.to].label}</li>`).join("")}</ul></details>`
      : "<div>No status changes.</div>";
    const unknown = r.unknown_names.length ? `<details><summary>${r.unknown_names.length} name(s) without item data</summary><ul>${r.unknown_names.map((n) => `<li>${esc(n)}</li>`).join("")}</ul></details>` : "";
    toast(`<b>Imported ${r.scanned} scanned items</b> — ${c.done || 0} done · ${c.unfinished || 0} unfinished · ${c.not_owned || 0} not owned${r.new ? ` · ${r.new} new` : ""}${changed}${unknown}`, false, 15000);
    await load();
  } catch (e) { toast("Import failed: " + esc(e.message), true); }
  btn.disabled = false;
}

/* ------------------------------------------------------------------ *
 * Events
 * ------------------------------------------------------------------ */
function setFilter(patchObj) {
  Object.assign(F, patchObj);
  saveFilters();
  renderAll();
}

let qTimer;
$("#q").addEventListener("input", (e) => { const v = e.target.value; clearTimeout(qTimer); qTimer = setTimeout(() => setFilter({ q: v }), 120); });
$("#qLoc").addEventListener("change", (e) => setFilter({ qLoc: e.target.checked }));
$("#qMat").addEventListener("change", (e) => setFilter({ qMat: e.target.checked }));
$("#fCategory").addEventListener("change", (e) => setFilter({ category: e.target.value }));
$("#fPrime").addEventListener("change", (e) => setFilter({ prime: e.target.value }));
$("#fWish").addEventListener("change", (e) => setFilter({ wish: e.target.value }));
$("#fTier").addEventListener("change", (e) => setFilter({ tier: e.target.value === "planned" ? "planned" : +e.target.value }));
$("#sort").addEventListener("change", (e) => setFilter({ sort: e.target.value }));
$("#viewGrid").addEventListener("click", () => setFilter({ view: "grid" }));
$("#viewList").addEventListener("click", () => setFilter({ view: "list" }));
$("#btnReset").addEventListener("click", () => { F = { ...DEFAULT_FILTERS, view: F.view, page: F.page }; saveFilters(); renderAll(); });
$("#brandSwitch").addEventListener("click", () => { setFilter({ page: F.page === "sets" ? "arsenal" : "sets" }); window.scrollTo(0, 0); });
// edit counts in output/prime_parts.json; the toast offers an undo
async function editPrime(changes, msg) {
  const before = Object.fromEntries(Object.keys(changes).map((k) => [k, PRIME.parts[k] || 0]));
  const send = async (parts) => {
    const res = await fetchJSON("/api/prime-parts", {
      method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ parts }),
    });
    PRIME = res.primeParts;
    renderSets();
  };
  try { await send(changes); } catch (err) { return toast(esc(err.message), true); }
  const t = toast(`${msg} <button class="btn small" data-undo>Undo</button>`, false, 8000);
  t.querySelector("[data-undo]").addEventListener("click", async () => {
    t.remove();
    try { await send(before); } catch (err) { toast(esc(err.message), true); }
  });
}

$("#sets").addEventListener("click", (e) => {
  const show = e.target.closest("[data-sets-show]");
  if (show) return setFilter({ setsShow: show.dataset.setsShow });
  const mode = e.target.closest("[data-sets-mode]");
  if (mode) return setFilter({ setsMode: mode.dataset.setsMode });
  const ssort = e.target.closest("[data-sets-sort]");
  if (ssort) return setFilter({ setsSort: ssort.dataset.setsSort });
  const psort = e.target.closest("[data-parts-sort]");
  if (psort) return setFilter({ partsSort: psort.dataset.partsSort });
  const dec = e.target.closest("[data-part-dec]");
  if (dec) {
    const k = dec.dataset.partDec;
    return editPrime({ [k]: Math.max(0, (PRIME.parts[k] || 0) - 1) }, `Removed one ${esc(titleCase(k))}.`);
  }
  const rm = e.target.closest("[data-set-remove]");
  if (rm) {
    const s = primeSets().find((x) => x.i.key === rm.dataset.setRemove);
    if (!s?.sets) return;
    const changes = Object.fromEntries(s.rows.map((r) => [partKey(s.i, r.c), r.have - r.need]));
    return editPrime(changes, `Removed one ${esc(s.i.name)} set.`);
  }
  const open = e.target.closest("[data-open]");
  if (open) openDrawer(open.dataset.open);
});
$("#sets").addEventListener("change", (e) => {
  if (e.target.id === "setsHideUnowned") setFilter({ setsHideUnowned: e.target.checked });
  if (e.target.id === "setsFarm") setFilter({ setsFarm: e.target.checked });
  if (e.target.id === "partsSpare") setFilter({ partsSpare: e.target.checked });
});
$("#btnRefresh").addEventListener("click", startRefresh);
// theme picker (the saved theme is applied early by an inline script in index.html)
$("#theme").value = document.documentElement.dataset.theme || "default";
$("#theme").addEventListener("change", (e) => {
  const t = e.target.value;
  if (t === "default") delete document.documentElement.dataset.theme;
  else document.documentElement.dataset.theme = t;
  try { localStorage.setItem("wf.theme", t); } catch {}
});
$("#btnImport").addEventListener("click", importScan);
$("#btnStats").addEventListener("click", (e) => {
  const p = $("#statsPanel");
  p.hidden = !p.hidden;
  e.currentTarget.setAttribute("aria-expanded", String(!p.hidden));
  if (!p.hidden) renderStats();
});
$("#statsPanel").addEventListener("click", (e) => {
  const b = e.target.closest("[data-cat]");
  if (!b) return;
  setFilter({ category: F.category === b.dataset.cat ? "" : b.dataset.cat });
});
$("#statusChips").addEventListener("click", (e) => {
  const b = e.target.closest("[data-status]");
  if (!b) return;
  const s = b.dataset.status;
  setFilter({ status: F.status.includes(s) ? F.status.filter((x) => x !== s) : [...F.status, s] });
});

$("#grid").addEventListener("click", (e) => {
  const chip = e.target.closest("[data-menu]");
  if (chip) { e.stopPropagation(); return showStatusMenu(chip.dataset.menu, chip); }
  const card = e.target.closest(".card");
  if (card) openDrawer(card.dataset.key);
});
$("#grid").addEventListener("keydown", (e) => {
  if (e.key === "Enter" && e.target.classList.contains("card")) openDrawer(e.target.dataset.key);
});

$("#statusMenu").addEventListener("click", (e) => {
  const b = e.target.closest("[data-menu-set]");
  if (!b) return;
  $("#statusMenu").hidden = true;
  setStatus(b.dataset.key, b.dataset.menuSet);
});
document.addEventListener("click", (e) => {
  if (!e.target.closest("#statusMenu") && !e.target.closest("[data-menu]")) $("#statusMenu").hidden = true;
});

$("#scrim").addEventListener("click", closeDrawer);
$("#drawerBody").addEventListener("click", async (e) => {
  const t = e.target;
  const key = openKey;
  if (t.closest("[data-close]")) return closeDrawer();
  const st = t.closest("[data-set-status]");
  if (st) return setStatus(key, st.dataset.setStatus);
  const want = t.closest("[data-want]");
  if (want) {
    const n = +want.dataset.want;
    const body = n < 0 ? { wishlist: false, priority: 0 } : { wishlist: true, priority: n };
    const item = await patch(key, body).catch((err) => toast(esc(err.message), true));
    if (item) { updateCard(item); renderDrawer(); }
    return;
  }
  const more = t.closest("[data-more]");
  if (more) {
    const tpl = $(`template[data-rest="${CSS.escape(more.dataset.more)}"]`, more.closest(".drops"));
    more.closest("li").replaceWith(tpl.content.cloneNode(true));
    return;
  }
  const open = t.closest("[data-open]");
  if (open) { e.preventDefault(); return openDrawer(open.dataset.open); }
  if (t.closest("[data-add-build]")) return addBuild(key);
  if (t.closest("[data-planned]")) {
    try { const item = await patch(key, { planned: !BY_KEY.get(key).inv.planned }); renderDrawer(); updateCard(item); } catch (err) { toast(esc(err.message), true); }
    return;
  }
  const goto = t.closest("[data-goto-build]");
  if (goto) { const [k, id] = goto.dataset.gotoBuild.split("|"); return gotoBuild(k, id); }
  const buildEl = t.closest(".build");
  const bid = buildEl?.dataset.build;
  if (bid && activeBuild !== bid) {
    activeBuild = bid;
    $$(".build.active").forEach((el) => el.classList.remove("active"));
    buildEl.classList.add("active");
  }
  if (t.closest("[data-build-toggle]")) {
    openBuilds.has(bid) ? openBuilds.delete(bid) : openBuilds.add(bid);
    return renderDrawer();
  }
  const tierBtn = t.closest("[data-build-tier]");
  if (tierBtn) return editBuild(key, bid, (b) => { b.tags = tierTags(+tierBtn.dataset.buildTier); });
  if (t.closest("[data-build-del]")) {
    const b = findBuild(key, bid);
    if (!confirm(`Delete build "${b.name}"${b.screenshots.length ? ` and its ${b.screenshots.length} screenshot(s)` : ""}?`)) return;
    openBuilds.delete(bid);
    return saveBuilds(key, BY_KEY.get(key).inv.builds.filter((x) => x.id !== bid));
  }
  const unlink = t.closest("[data-unlink]");
  if (unlink) {
    const [k, id] = unlink.dataset.unlink.split("|");
    return editBuild(key, bid, (b) => { b.linked = b.linked.filter((l) => !(l.key === k && l.build === id)); });
  }
  const delLink = t.closest("[data-del-link]");
  if (delLink) return editBuild(key, bid, (b) => { b.links = b.links.filter((_, n) => n !== +delLink.dataset.delLink); });
  const delShot = t.closest("[data-del-shot]");
  if (delShot) {
    if (!confirm("Delete this screenshot?")) return;
    try {
      const rel = delShot.dataset.delShot.split("/").map(encodeURIComponent).join("/");
      const res = await fetchJSON(buildApi(key, bid) + "/screenshots/" + rel, { method: "DELETE" });
      BY_KEY.get(key).inv = { ...blankEntry(), ...res.entry };
      renderDrawer(); updateCard(BY_KEY.get(key));
    } catch (err) { toast(esc(err.message), true); }
    return;
  }
  if (t.matches("[data-zoom]")) {
    $("#lightbox img").src = t.src;
    $("#lightbox").hidden = false;
  }
});
$("#drawerBody").addEventListener("change", async (e) => {
  const t = e.target;
  const key = openKey;
  if (t.matches("[data-part]")) {
    // multi-count parts: ticking copy k means "own k", unticking it means "own k-1"
    const val = t.dataset.copy ? (t.checked ? +t.dataset.copy : +t.dataset.copy - 1) : t.checked;
    const parts = { ...BY_KEY.get(key).inv.parts, [t.dataset.part]: val };
    try { const item = await patch(key, { parts }); renderDrawer(); updateCard(item); } catch (err) { toast(esc(err.message), true); }
  } else if (t.matches("[data-shot-input]")) {
    uploadShots([...t.files], t.closest(".build").dataset.build);
  } else if (t.matches("[data-build-name]")) {
    const name = t.value.trim() || "Build";
    editBuild(key, t.closest(".build").dataset.build, (b) => { b.name = name; });
  } else if (t.matches("[data-link-build]")) {
    const bid = t.closest(".build").dataset.build;
    const opt = allBuildOptions(bid).find((o) => o.label === t.value);
    if (!opt) { if (t.value) toast("Pick a build from the suggestions.", true); return; }
    editBuild(key, bid, (b) => {
      if (!b.linked.some((l) => l.key === opt.key && l.build === opt.build)) b.linked.push({ key: opt.key, build: opt.build });
    });
  }
});
$("#drawerBody").addEventListener("toggle", (e) => {
  if (e.target.matches?.("details.farm")) farmOpen = e.target.open;
}, true);
$("#drawerBody").addEventListener("input", (e) => {
  if (e.target.id === "notes") scheduleNotesSave(openKey, e.target.value);
  else if (e.target.matches("[data-build-notes]")) scheduleBuildNotes(openKey, e.target.closest(".build").dataset.build, e.target.value);
});
$("#drawerBody").addEventListener("submit", async (e) => {
  if (!e.target.matches("[data-link-form]")) return;
  e.preventDefault();
  const fd = new FormData(e.target);
  const link = { label: fd.get("label").trim(), url: fd.get("url").trim() };
  editBuild(openKey, e.target.closest(".build").dataset.build, (b) => { b.links.push(link); });
});
$("#drawerBody").addEventListener("dragover", (e) => {
  const dz = e.target.closest("[data-dropzone]");
  if (dz) { e.preventDefault(); dz.classList.add("over"); }
});
$("#drawerBody").addEventListener("dragleave", (e) => e.target.closest("[data-dropzone]")?.classList.remove("over"));
$("#drawerBody").addEventListener("drop", (e) => {
  const dz = e.target.closest("[data-dropzone]");
  if (!dz) return;
  e.preventDefault();
  dz.classList.remove("over");
  uploadShots([...e.dataTransfer.files], dz.closest(".build").dataset.build);
});
document.addEventListener("paste", (e) => {
  if (!openKey) return;
  const files = [...(e.clipboardData?.files || [])].filter((f) => f.type.startsWith("image/"));
  if (!files.length) return;
  e.preventDefault();
  const builds = BY_KEY.get(openKey).inv.builds;
  const target = builds.find((b) => b.id === activeBuild) || (builds.length === 1 ? builds[0] : null);
  if (!target) return toast(builds.length ? "Click the build you want the screenshot in, then paste." : "Add a build first (+ New build), then paste.", true);
  openBuilds.add(target.id);
  uploadShots(files, target.id);
});
$("#lightbox").addEventListener("click", () => ($("#lightbox").hidden = true));

const isTyping = () => {
  const el = document.activeElement;
  return !!el && (/^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName) || el.isContentEditable);
};
function focusSearch() {
  const q = $("#q");
  q.focus();
  q.select();
}
// capture phase on window, so the browser's quick-find / extensions don't get "/" first
window.addEventListener("keydown", (e) => {
  if (e.key === "Escape") {
    if (!$("#lightbox").hidden) $("#lightbox").hidden = true;
    else if (!$("#statusMenu").hidden) $("#statusMenu").hidden = true;
    else if (openKey) closeDrawer();
    return;
  }
  const slash = (e.key === "/" || e.code === "Slash" || e.code === "NumpadDivide") && !e.ctrlKey && !e.metaKey && !e.altKey;
  const ctrlK = (e.ctrlKey || e.metaKey) && !e.altKey && e.key.toLowerCase() === "k";
  if (ctrlK || (slash && !isTyping())) {
    e.preventDefault();
    e.stopPropagation();
    if (openKey && ctrlK) closeDrawer();
    focusSearch();
  }
}, true);

load().catch((e) => toast("Could not load data: " + esc(e.message), true, 0));
