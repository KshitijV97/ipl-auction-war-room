// Results page. Everything is drawn from results.json (written by scripts/export_site_results.py)
// and, when present, photos.json (written by scripts/fetch_player_photos.py).
const NS = "http://www.w3.org/2000/svg";
const YEARS = ["2023", "2024", "2025", "2026"];
const PAGE = 12;
const state = { view: "teams", year: "2026", sort: "price", shown: PAGE };
let DATA;
let PHOTOS = {};

function el(tag, attrs = {}, text) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  if (text !== undefined) node.textContent = text;
  return node;
}
function svg(tag, attrs = {}, text) {
  const node = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  if (text !== undefined) node.textContent = text;
  return node;
}

const cr = (v) => `₹${v.toFixed(2)} Cr`;
const f3 = (v) => v.toFixed(3);
const pct = (v) => `${Math.round(v * 100)}%`;
const ROLE = { Batter: "Batter", Wicketkeeper: "Keeper", Bowler: "Bowler", "All-Rounder": "All-rounder" };
const ROLE_CLASS = { Batter: "bat", Wicketkeeper: "bat", Bowler: "bowl", "All-Rounder": "all" };
// Franchise colours: [background, text]. Used for avatars and card accents only.
const TEAMS = {
  CSK: ["#f9cd05", "#1a1a1a"], MI: ["#004ba0", "#fff"], RCB: ["#c4161c", "#fff"],
  KKR: ["#3a225d", "#fff"], DC: ["#17479e", "#fff"], SRH: ["#d9480f", "#fff"],
  RR: ["#b4145a", "#fff"], PBKS: ["#b3122a", "#fff"], GT: ["#1c2c5b", "#fff"], LSG: ["#0b6fb0", "#fff"],
};

const VIEWS = {
  teams: { label: "Teams" },
  all: { label: "All players", blurb: "All players", test: () => true },
  batters: { label: "Batters", blurb: "Batters and wicketkeepers", test: (p) => p.role === "Batter" || p.role === "Wicketkeeper" },
  bowlers: { label: "Bowlers", blurb: "Bowlers", test: (p) => p.role === "Bowler" },
  allrounders: { label: "All-rounders", blurb: "All-rounders", test: (p) => p.role === "All-Rounder" },
  indian: { label: "Indian", blurb: "Indian players", test: (p) => p.origin === "indian" },
  overseas: { label: "Overseas", blurb: "Overseas players", test: (p) => p.origin === "overseas" },
};

const SORTS = {
  price: (a, b) => b.price - a.price,
  premium: (a, b) => b.price / b.base - a.price / a.base || b.price - a.price,
  miss: (a, b) => b.price - b.band[2] - (a.price - a.band[2]) || b.price - a.price,
  name: (a, b) => a.name.localeCompare(b.name),
};

/* ---------- Shareable URLs: ?view=batters&year=all&sort=above-baseline ---------- */

// URL names for the sort keys, so links read well in a thread.
const SORT_SLUGS = { price: "price", premium: "jump-over-base", miss: "above-baseline", name: "name" };
const SLUG_SORTS = Object.fromEntries(Object.entries(SORT_SLUGS).map(([k, v]) => [v, k]));

function readURL() {
  const q = new URLSearchParams(location.search);
  const view = q.get("view"), year = q.get("year");
  const sort = SLUG_SORTS[q.get("sort")] || (SORTS[q.get("sort")] ? q.get("sort") : null);
  if (VIEWS[view]) state.view = view;
  if (sort) {
    state.sort = sort;
    // A sort only applies to player lists, so a bare ?sort= opens every player.
    if (!VIEWS[view] || view === "teams") state.view = "all";
  }
  if (YEARS.includes(year) || year === "all") state.year = year;
  document.querySelector("[data-sort]").value = state.sort;
}

function writeURL() {
  const q = new URLSearchParams();
  if (state.view !== "teams") q.set("view", state.view);
  if (state.year !== "2026") q.set("year", state.year);
  if (state.view !== "teams" && state.sort !== "price") q.set("sort", SORT_SLUGS[state.sort]);
  const search = q.toString();
  history.replaceState(null, "", (search ? `?${search}` : location.pathname) + location.hash);
}

function players(year) {
  const years = year === "all" ? YEARS : [year];
  return years.flatMap((y) => DATA.auctions[y].players.map((p) => ({ ...p, year: y })));
}

/* ---------- Pieces ---------- */

function initials(name) {
  const parts = name.replace(/[^A-Za-z ]/g, "").split(/\s+/).filter(Boolean);
  return ((parts[0]?.[0] || "") + (parts.length > 1 ? parts[parts.length - 1][0] : "")).toUpperCase();
}

function avatar(p, size) {
  const [bg, fg] = TEAMS[p.team] || ["#4b5a52", "#fff"];
  const wrap = el("span", { class: `avatar avatar--${size}`, "aria-hidden": "true" });
  wrap.style.setProperty("--tc", bg);
  wrap.style.setProperty("--tf", fg);
  const fallback = () => wrap.replaceChildren(el("span", { class: "avatar-initials" }, initials(p.name)));
  const photo = PHOTOS[p.name];
  if (photo) {
    const img = el("img", { src: photo.file, alt: "", loading: "lazy", decoding: "async" });
    img.addEventListener("error", fallback);
    wrap.append(img);
  } else {
    fallback();
  }
  return wrap;
}

function bandStatus(p) {
  const [lo, , hi] = p.band;
  if (p.price > hi) return ["above", "Above band"];
  if (p.price < lo) return ["below", "Below band"];
  return ["in", "In band"];
}

function multiple(p) {
  return p.price === p.base ? "at base price" : `${(p.price / p.base).toFixed(1)}× base price`;
}

// A local-scale track: shaded served baseline band, median tick, actual price dot.
function bandTrack(p) {
  const [lo, mid, hi] = p.band;
  const from = Math.min(lo, p.price), to = Math.max(hi, p.price);
  const pad = (to - from || 0.1) * 0.08;
  const x = (v) => ((v - from + pad) / (to - from + 2 * pad)) * 100;
  const [kind, word] = bandStatus(p);
  const track = el("div", { class: "track", role: "img",
    "aria-label": `Baseline band ${cr(lo)} to ${cr(hi)}, median ${cr(mid)}. Actual ${cr(p.price)}. ${word}.` });
  const band = el("span", { class: "track-band" });
  band.style.left = `${x(lo)}%`;
  band.style.width = `${Math.max(1, x(hi) - x(lo))}%`;
  const tick = el("span", { class: "track-mid" });
  tick.style.left = `${x(mid)}%`;
  const dot = el("span", { class: `track-dot track-dot--${kind}` });
  dot.style.left = `${x(p.price)}%`;
  track.append(band, tick, dot);
  return track;
}

function roleChip(p) {
  return el("span", { class: `chip chip--${ROLE_CLASS[p.role]}` }, ROLE[p.role] + (p.origin === "overseas" ? " · OS" : ""));
}

function statusPill(p) {
  const [kind, word] = bandStatus(p);
  return el("span", { class: `pill pill--${kind}` }, word);
}

/* ---------- Player card (player views) ---------- */

function playerCard(p, showYear) {
  const [bg, fg] = TEAMS[p.team] || ["#4b5a52", "#fff"];
  const card = el("li", { class: "pcard" });
  card.style.setProperty("--tc", bg);
  card.style.setProperty("--tf", fg);

  const top = el("div", { class: "pcard-top" });
  const who = el("div", { class: "pcard-who" });
  who.append(el("strong", { class: "pcard-name" }, p.name));
  const tags = el("div", { class: "pcard-tags" });
  tags.append(el("span", { class: "teamtag" }, p.team), roleChip(p));
  if (showYear) tags.append(el("span", { class: "yeartag" }, p.year));
  who.append(tags);
  const price = el("div", { class: "pcard-price" });
  price.append(el("strong", {}, cr(p.price)), el("span", {}, multiple(p)));
  top.append(avatar(p, "lg"), who, price);

  const foot = el("div", { class: "pcard-foot" });
  foot.append(statusPill(p),
    el("span", { class: "range" }, `Baseline band ${cr(p.band[0])} to ${cr(p.band[2])}`));

  card.append(top, bandTrack(p), foot);
  return card;
}

/* ---------- Team card (teams view) ---------- */

function miniRow(p, showYear) {
  const li = el("li", { class: "mini" });
  const name = el("div", { class: "mini-name" });
  name.append(el("strong", {}, p.name));
  const sub = el("span", { class: "mini-sub" });
  sub.append(roleChip(p));
  if (showYear) sub.append(` ${p.year}`);
  name.append(sub);
  const price = el("div", { class: "mini-price" });
  price.append(el("strong", {}, cr(p.price)), statusPill(p));
  li.append(avatar(p, "sm"), name, price);
  return li;
}

function renderTeams(root, list, year) {
  const teams = {};
  list.forEach((p) => (teams[p.team] ??= []).push(p));
  const rows = Object.entries(teams)
    .map(([code, ps]) => ({ code, ps: ps.sort(SORTS.price), total: ps.reduce((s, p) => s + p.price, 0) }))
    .sort((a, b) => b.total - a.total);
  const maxTotal = rows[0].total;
  const grid = el("div", { class: "teamgrid" });
  rows.forEach(({ code, ps, total }) => {
    const [bg, fg] = TEAMS[code] || ["#4b5a52", "#fff"];
    const card = el("section", { class: "team" });
    card.style.setProperty("--tc", bg);
    card.style.setProperty("--tf", fg);

    const head = el("header", { class: "team-head" });
    head.append(el("h3", {}, code), el("span", { class: "team-total" }, cr(total)));

    const spend = el("div", { class: "spend", role: "presentation" });
    const fill = el("span");
    fill.style.width = `${(total / maxTotal) * 100}%`;
    spend.append(fill);

    const os = ps.filter((p) => p.origin === "overseas").length;
    const roles = { bat: 0, bowl: 0, all: 0 };
    ps.forEach((p) => roles[ROLE_CLASS[p.role]]++);
    const sub = el("p", { class: "team-sub" },
      `${ps.length} players · ${os} overseas · ${roles.bat} batters/keepers · ${roles.bowl} bowlers · ${roles.all} all-rounders`);

    const faces = el("div", { class: "faces", "aria-hidden": "true" });
    ps.slice(0, 6).forEach((p) => faces.append(avatar(p, "md")));

    const minis = el("ul", { class: "minis" });
    ps.slice(0, 4).forEach((p) => minis.append(miniRow(p, year === "all")));
    card.append(head, spend, sub, faces, minis);
    if (ps.length > 4) {
      const det = el("details", { class: "more" });
      det.append(el("summary", {}, `Show all ${ps.length} players`));
      const rest = el("ul", { class: "minis" });
      ps.slice(4).forEach((p) => rest.append(miniRow(p, year === "all")));
      det.append(rest);
      card.append(det);
    }
    grid.append(card);
  });
  root.append(grid);
}

/* ---------- Stats and view ---------- */

function stat(label, value, sub) {
  const d = el("div", { class: "stat" });
  d.append(el("span", { class: "stat-label" }, label), el("span", { class: "stat-value" }, value));
  if (sub) d.append(el("span", { class: "stat-sub" }, sub));
  return d;
}

function renderStats(list) {
  const root = document.querySelector("[data-stats]");
  root.replaceChildren();
  if (!list.length) return;
  const total = list.reduce((s, p) => s + p.price, 0);
  const atBase = list.filter((p) => p.price === p.base).length / list.length;
  const inBand = list.filter((p) => bandStatus(p)[0] === "in").length / list.length;
  const top = list.reduce((a, b) => (b.price > a.price ? b : a), list[0]);
  root.append(
    stat("Players sold", String(list.length)),
    stat("Total spent", cr(total)),
    stat("Average price", cr(total / list.length)),
    stat("Sold at base price", pct(atBase)),
    stat("Inside the baseline band", pct(inBand), "80% is the nominal target"),
    stat("Biggest buy", cr(top.price), `${top.name}, ${top.team}`),
  );
}

function bandNote() {
  const note = el("details", { class: "bandnote" });
  note.append(el("summary", {}, "How to read the baseline band"));
  note.append(el("p", {},
    `The served band comes from ${DATA.band_model}. It spans the 10th to the 90th percentile of past sold-price ratios for a player's base-price group. Each year shown is fitted without that year's sales. The shaded strip is the band, the tick is its median, and the dot is the real price: green inside, orange above, hollow below. This is a historical price comparison conditional on sale, not a player valuation or a bid ceiling.`));
  return note;
}

function renderView() {
  const view = VIEWS[state.view];
  const root = document.querySelector("[data-view]");
  root.replaceChildren();
  const yearLabel = state.year === "all" ? "2023 to 2026" : state.year;
  const kind = state.year !== "all" ? DATA.auctions[state.year].type : null;

  let list = players(state.year);
  if (view.test) list = list.filter(view.test);
  renderStats(list);

  root.append(el("h2", {}, state.view === "teams"
    ? `What each team bought, ${yearLabel}`
    : `${view.blurb}, ${yearLabel}`));
  if (kind) root.append(el("p", { class: "lead-in" },
    `${state.year} was a ${kind} auction. Retained players are not listed.`));
  root.append(bandNote());

  if (!list.length) {
    root.append(el("p", {}, "No players in this view."));
  } else if (state.view === "teams") {
    renderTeams(root, list, state.year);
  } else {
    const sorted = [...list].sort(SORTS[state.sort]);
    const grid = el("ul", { class: "pgrid" });
    sorted.slice(0, state.shown).forEach((p) => grid.append(playerCard(p, state.year === "all")));
    root.append(grid);
    if (sorted.length > state.shown) {
      const more = el("button", { type: "button", class: "showmore" },
        `Show ${Math.min(PAGE, sorted.length - state.shown)} more (${state.shown} of ${sorted.length})`);
      more.addEventListener("click", () => { state.shown += PAGE; renderView(); });
      root.append(more);
    } else {
      root.append(el("p", { class: "end" }, `All ${sorted.length} shown.`));
    }
  }
}

/* ---------- Controls ---------- */

function tabs(root, items, current, onPick) {
  root.replaceChildren();
  items.forEach(([key, label]) => {
    const b = el("button", { type: "button", "aria-pressed": String(key === current) }, label);
    b.addEventListener("click", () => onPick(key));
    root.append(b);
  });
}

function update() {
  if (state.view === "teams" && state.year === "all") state.year = "2026";
  state.shown = PAGE;
  tabs(document.querySelector("[data-views]"),
    Object.entries(VIEWS).map(([k, v]) => [k, v.label]), state.view,
    (k) => { state.view = k; update(); });
  const years = YEARS.map((y) => [y, y]);
  if (state.view !== "teams") years.push(["all", "All years"]);
  tabs(document.querySelector("[data-years]"), years, state.year,
    (y) => { state.year = y; update(); });
  document.querySelector("[data-sort-wrap]").hidden = state.view === "teams";
  renderView();
  writeURL();
}

/* ---------- Model results ---------- */

const STATUS = { usable: "Usable", baseline: "Baseline used", unknown: "Not testable" };
function sentence(s) { return s.charAt(0).toUpperCase() + s.slice(1); }

function renderVerdicts(root, verdicts) {
  verdicts.filter((v) => v.status !== "note").forEach((v) => {
    const card = el("article", { class: `verdict verdict--${v.status}` });
    card.append(el("span", { class: "badge" }, STATUS[v.status]), el("h4", {}, v.name), el("p", {}, sentence(v.reason)));
    root.append(card);
  });
}

// One dot plot: a row per fold, model (blue circle) against baseline (orange diamond).
function dotPlot({ rows, lowerBetter, fmt, label }) {
  const W = 640, left = 110, right = 200, rowH = 46, top = 28, bottom = 30;
  const H = top + rows.length * rowH + bottom;
  const values = rows.flatMap((r) => [r.model, r.baseline]);
  let lo = Math.min(...values), hi = Math.max(...values);
  const pad = (hi - lo || 0.01) * 0.25;
  lo -= pad; hi += pad;
  const x = (v) => left + ((v - lo) / (hi - lo)) * (W - left - right);
  const diamond = (cx, cy, r) => `${cx},${cy - r} ${cx + r},${cy} ${cx},${cy + r} ${cx - r},${cy}`;

  const chart = svg("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", class: "dotplot" });
  const spoken = rows.map((r) => `${r.year}: model ${fmt(r.model)}, baseline ${fmt(r.baseline)}`).join("; ");
  chart.append(svg("title", {}, `${label}. ${lowerBetter ? "Lower" : "Higher"} is better. ${spoken}.`));
  chart.append(svg("text", { x: left, y: 14, class: "axis-note" }, lowerBetter ? "← better (lower)" : "better (higher) →"));

  rows.forEach((r, i) => {
    const y = top + i * rowH + rowH / 2;
    const g = svg("g", { class: r.diagnostic ? "row row--diag" : "row" });
    g.append(svg("text", { x: 0, y: y + 5, class: "row-label" }, r.diagnostic ? `${r.year} mega` : String(r.year)));
    g.append(svg("line", { x1: left, x2: W - right, y1: y, y2: y, class: "grid" }));
    g.append(svg("line", { x1: x(r.model), x2: x(r.baseline), y1: y, y2: y, class: "link" }));
    g.append(svg("polygon", { points: diamond(x(r.baseline), y, 8), class: "mark-baseline" }));
    g.append(svg("circle", { cx: x(r.model), cy: y, r: 7, class: "mark-model" }));
    const diff = r.model - r.baseline;
    const better = lowerBetter ? diff < 0 : diff > 0;
    const tie = Math.abs(diff) < 0.0005;
    const word = tie ? "tie" : better ? "model better" : "model worse";
    const sign = diff > 0 ? "+" : diff < 0 ? "−" : "";
    g.append(svg("text", { x: W - right + 14, y: y - 2, class: "val" }, `${fmt(r.model)} vs ${fmt(r.baseline)}`));
    g.append(svg("text", { x: W - right + 14, y: y + 14, class: `gap gap--${tie ? "tie" : better ? "good" : "bad"}` },
      `${word} (${sign}${fmt(Math.abs(diff))})`));
    chart.append(g);
  });

  const key = svg("g", { class: "key", transform: `translate(${left}, ${H - 8})` });
  key.append(svg("circle", { cx: 6, cy: -4, r: 5, class: "mark-model" }), svg("text", { x: 18, y: 0 }, "model"));
  key.append(svg("polygon", { points: diamond(86, -4, 6), class: "mark-baseline" }), svg("text", { x: 98, y: 0 }, "baseline"));
  chart.append(key);
  return chart;
}

function table(headers, body) {
  const t = el("table", { class: "rules-table rules-table--data" });
  const head = el("tr");
  headers.forEach((h) => head.append(el("th", { scope: "col" }, h)));
  const thead = el("thead");
  thead.append(head);
  t.append(thead);
  const tb = el("tbody");
  body.forEach((cells) => {
    const tr = el("tr");
    cells.forEach((c) => tr.append(el("td", {}, c)));
    tb.append(tr);
  });
  t.append(tb);
  const scroll = el("div", { class: "tablescroll" });
  scroll.append(t);
  return scroll;
}

function renderMarket(root, models) {
  const info = {
    price: "Pinball loss on the 10th, 50th and 90th percentile price (lower is better)",
    buyer: "Log loss over teams that could buy (lower is better; 2.303 is guessing)",
  };
  models.forEach((m) => {
    const sec = el("section", { class: "result" });
    sec.append(el("h4", {}, m.title), el("p", { class: "metric" }, info[m.key]));
    sec.append(dotPlot({ rows: m.folds, lowerBetter: true, fmt: f3, label: m.title }));
    const extra = m.key === "buyer" ? "Real buyer in top 3" : "Share inside 80% band";
    const rows = m.folds.map((f) => {
      const c = m.key === "buyer" ? f.top3 : f.coverage;
      return [f.diagnostic ? `${f.year} (mega)` : String(f.year), String(f.rows),
        `${f3(f.model)} / ${f3(f.baseline)}`, c ? `${pct(c.model)} / ${pct(c.baseline)}` : ""];
    });
    const det = el("details", { class: "more" });
    det.append(el("summary", {}, "Show the numbers"));
    det.append(table(["Test year", "Sold players", "Score, model / baseline", `${extra}, model / baseline`], rows));
    sec.append(det);
    root.append(sec);
  });
}

function renderValuation(root, v) {
  document.querySelector("[data-valuation-verdict]").textContent = v.verdict;
  [
    ["Rank correlation of predicted and actual points", "Spearman, higher is better", "spearman", false, 3],
    ["Error in matches played", "Mean absolute error in matches, lower is better", "mae", true, 2],
  ].forEach(([title, metric, key, lower, digits]) => {
    const rows = v.folds.map((f) => ({ year: f.year, model: f[key].model, baseline: f[key].baseline }));
    const sec = el("section", { class: "result" });
    sec.append(el("h4", {}, title), el("p", { class: "metric" }, metric));
    sec.append(dotPlot({ rows, lowerBetter: lower, fmt: (n) => n.toFixed(digits), label: title }));
    root.append(sec);
  });
}

function renderReplay(root, replay) {
  Object.entries(replay).forEach(([k, v]) => {
    const wrap = el("div");
    wrap.append(el("dt", {}, k), el("dd", {}, v));
    root.append(wrap);
  });
}

function renderCredits(photos) {
  const names = Object.keys(photos);
  if (!names.length) return;
  const box = document.querySelector("[data-credits]");
  const list = document.querySelector("[data-credit-list]");
  names.forEach((name) => {
    const ph = photos[name];
    const li = el("li");
    li.append(`${name}: `, el("a", { href: ph.page, rel: "noopener" }, `${ph.artist}, ${ph.licence}`));
    list.append(li);
  });
  box.hidden = false;
}

/* ---------- Boot ---------- */

document.querySelector("[data-sort]").addEventListener("change", (e) => {
  state.sort = e.target.value;
  state.shown = PAGE;
  renderView();
  writeURL();
});

const photosReady = fetch("photos.json")
  .then((r) => (r.ok ? r.json() : { photos: {} }))
  .catch(() => ({ photos: {} }));

Promise.all([fetch("results.json").then((r) => r.json()), photosReady])
  .then(([d, ph]) => {
    DATA = d;
    PHOTOS = ph.photos || {};
    document.querySelector("[data-meta]").textContent = `Generated ${d.generated} from commit ${d.commit}.`;
    readURL();
    update();
    renderVerdicts(document.querySelector("[data-verdicts]"), d.market_verdicts);
    renderMarket(document.querySelector("[data-market]"), d.market_models);
    renderValuation(document.querySelector("[data-valuation]"), d.valuation);
    renderReplay(document.querySelector("[data-replay]"), d.replay);
    renderCredits(PHOTOS);
  })
  .catch((e) => {
    document.querySelector("[data-view]").textContent = "Could not load results.json.";
    console.error(e);
  });
