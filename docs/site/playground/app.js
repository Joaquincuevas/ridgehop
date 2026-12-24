// ridgehop web map: place A and B, sample terrain in the browser, run ridgehop's Python model with Pyodide.
// Pure helpers live in core.js; the Python side is src/ridgehop/webmap.py. Tracking issue: #226.
import {
  addRecent,
  DEFAULTS,
  MAX_LAT,
  TERRAIN_URL,
  TERRAIN_ZOOM,
  cliCommand,
  decodeTerrarium,
  formatHash,
  formatLatLon,
  parseHash,
  parseLatLon,
  parseRecent,
  sampleElevation,
  tilesFor,
} from "./core.js";

const PYODIDE_URL = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs";
// Used until scripts/build_playground.py writes presets.json with every preset (#232).
const FALLBACK_PRESETS = [
  "meshtastic/US/LONG_FAST", "meshtastic/US/LONG_SLOW", "meshtastic/US/MEDIUM_FAST", "meshtastic/US/SHORT_FAST",
  "meshtastic/EU_868/LONG_FAST", "meshtastic/EU_868/LONG_SLOW", "meshtastic/EU_868/MEDIUM_FAST",
  "meshtastic/EU_433/LONG_FAST", "meshtastic/ANZ/LONG_FAST", "meshtastic/ANZ/LONG_SLOW", "meshtastic/NZ_865/LONG_FAST",
  "meshtastic/BR_902/LONG_FAST", "meshtastic/IN/LONG_FAST", "meshtastic/JP/LONG_FAST", "meshtastic/KR/LONG_FAST",
  "meshtastic/TW/LONG_FAST", "meshtastic/CN/LONG_FAST", "meshtastic/RU/LONG_FAST", "meshtastic/TH/LONG_FAST",
  "meshtastic/MY_919/LONG_FAST", "meshtastic/SG_923/LONG_FAST", "meshtastic/PH_915/LONG_FAST",
  "meshtastic/UA_433/LONG_FAST", "meshtastic/KZ_863/LONG_FAST", "meshtastic/NP_865/LONG_FAST",
  "meshtastic/LORA_24/LONG_FAST",
];
const GLUE = `
import json
from ridgehop import webmap

def _plan(s):
    q = json.loads(s)
    return json.dumps(webmap.plan(q["a"], q["b"]))

def _check(s):
    q = json.loads(s)
    r = webmap.check(q["a"], q["b"], q["elevation_m"], q["step_m"], q["preset"], q["ha"], q["hb"], q["lats"], q["lons"])
    return json.dumps(r, default=float)
`;
// The example in the form's placeholders: a hill in Santiago, Chile, and the foothills 10 km away.
const EXAMPLE = "a=-33.42530,-70.63310&b=-33.39610,-70.53690&preset=meshtastic/US/LONG_FAST&ha=2&hb=2";
const RECENT_KEY = "ridgehop.recent"; // only in this browser; nothing is sent anywhere
const COLORS = { reachable: "#5ee0a0", marginal: "#f5b84a", unreachable: "#ff6b5e" };
const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
const $ = (id) => document.getElementById(id);

const state = { a: null, b: null, preset: DEFAULTS.preset, ha: DEFAULTS.ha, hb: DEFAULTS.hb };
let presetList = FALLBACK_PRESETS;
let fullPresetList = false;
let runId = 0;

// ---------- map ----------
const map = L.map("map", { worldCopyJump: true, zoomControl: true }).setView([20, 0], 2);
L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  maxZoom: 19,
  attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
}).addTo(map);
const icon = (cls, text) => L.divIcon({ className: "", html: `<div class="rh-marker ${cls}">${text}</div>`, iconSize: [28, 28], iconAnchor: [14, 14] });
const markers = { a: null, b: null };
let line = null;
let obsMarker = null;
let ignoreClicksUntil = 0; // releasing a dragged marker can also fire a click on the map

function placeMarker(which) {
  const p = state[which];
  if (!p) {
    if (markers[which]) map.removeLayer(markers[which]);
    markers[which] = null;
    return;
  }
  if (!markers[which]) {
    markers[which] = L.marker(p, { icon: icon(which, which.toUpperCase()), draggable: true, keyboard: true, title: `Point ${which.toUpperCase()}` })
      .on("dragstart", () => clearResult())
      .on("drag", (e) => { state[which] = [e.latlng.lat, e.latlng.lng]; drawLine(); syncFields(); })
      .on("dragend", () => { ignoreClicksUntil = performance.now() + 400; changed(); })
      .addTo(map);
  } else {
    markers[which].setLatLng(p);
  }
}

function drawLine(verdict) {
  if (line) map.removeLayer(line);
  line = null;
  if (!state.a || !state.b) return;
  line = L.polyline([state.a, state.b], {
    color: verdict ? COLORS[verdict] : "#e7e3d7",
    weight: verdict ? 4 : 2,
    opacity: 0.9,
    dashArray: verdict ? null : "6 6",
    interactive: false,
  }).addTo(map);
}

// Fit both points in the part of the map the panel does not cover (the panel floats over the map on wide screens).
function fitPoints() {
  const pts = [state.a, state.b].filter(Boolean);
  if (!pts.length) return;
  const overlay = window.matchMedia("(min-width: 701px)").matches;
  const left = overlay ? document.querySelector(".wm-panel").offsetWidth + 36 : 24;
  if (pts.length === 1) {
    map.setView(pts[0], Math.max(map.getZoom(), 11), { animate: !reduceMotion });
    if (overlay) map.panBy([-(left / 2), 0], { animate: false });
    return;
  }
  map.fitBounds(L.latLngBounds(pts), { paddingTopLeft: [left, 36], paddingBottomRight: [36, 36], animate: !reduceMotion });
}

function nearest(latlng) {
  const da = map.distance(latlng, state.a);
  const db = map.distance(latlng, state.b);
  return da <= db ? "a" : "b";
}

map.on("click", (e) => {
  if (performance.now() < ignoreClicksUntil) return;
  const p = [e.latlng.lat, e.latlng.lng];
  const which = !state.a ? "a" : !state.b ? "b" : nearest(e.latlng);
  state[which] = p;
  changed();
});

// ---------- form, hash ----------
const fields = { a: $("a-in"), b: $("b-in"), ha: $("ha-in"), hb: $("hb-in"), preset: $("preset-in") };

// Follows what the fields show, not the committed state: hiding the hint when a field loses focus would move
// "Check link" from under the pointer and the click that took the focus would be lost.
function syncHint() {
  const typed = (k) => fields[k].value.trim() !== "";
  $("hint").hidden = typed("a") && typed("b");
  $("example").hidden = typed("a") || typed("b");
}

function syncFields() {
  for (const k of ["a", "b"]) {
    if (document.activeElement !== fields[k]) fields[k].value = state[k] ? formatLatLon(state[k]) : "";
    fields[k].removeAttribute("aria-invalid");
  }
  if (document.activeElement !== fields.ha) fields.ha.value = state.ha;
  if (document.activeElement !== fields.hb) fields.hb.value = state.hb;
  if (document.activeElement !== fields.preset) fields.preset.value = state.preset;
  syncHint();
}

function writeHash() {
  const frag = state.a || state.b ? formatHash(state) : "";
  history.replaceState(null, "", frag ? `#${frag}` : location.pathname + location.search);
}

function clearResult() {
  runId++;
  $("result").hidden = true;
  if (obsMarker) map.removeLayer(obsMarker);
  obsMarker = null;
  setBusy(false);
  setStatus("");
}

// Any change to A, B, heights or preset: redraw, keep the link current, drop the old result.
function changed() {
  placeMarker("a");
  placeMarker("b");
  drawLine();
  syncFields();
  writeHash();
  clearResult();
}

function onField(k) {
  const el = fields[k];
  if (k === "a" || k === "b") {
    if (el.value.trim() === "") { state[k] = null; changed(); return; }
    const p = parseLatLon(el.value);
    if (!p) { el.setAttribute("aria-invalid", "true"); return; }
    state[k] = p;
    changed();
    fitPoints();
  } else if (k === "ha" || k === "hb") {
    const h = Number(el.value);
    if (el.value === "" || !Number.isFinite(h) || h < 0 || h > 3000) { el.setAttribute("aria-invalid", "true"); return; }
    el.removeAttribute("aria-invalid");
    state[k] = h;
    changed();
  } else {
    const v = el.value.trim();
    if (!/^[A-Za-z0-9_./-]{1,80}$/.test(v) || (fullPresetList && !presetList.includes(v))) {
      el.setAttribute("aria-invalid", "true");
      return;
    }
    el.removeAttribute("aria-invalid");
    state.preset = v;
    changed();
  }
}
for (const k of Object.keys(fields)) fields[k].addEventListener("change", () => onField(k));
for (const k of ["a", "b"]) fields[k].addEventListener("input", syncHint);

function fillPresets() {
  const dl = $("presets");
  dl.replaceChildren(...presetList.map((p) => Object.assign(document.createElement("option"), { value: p })));
}

async function loadPresets() {
  try {
    const res = await fetch("presets.json");
    if (!res.ok) return;
    const names = (await res.json()).presets.map((p) => p.preset ?? p.name).filter(Boolean);
    if (names.length) {
      presetList = names;
      fullPresetList = true;
    }
  } catch {
    // presets.json is optional until #232; keep the short list.
  }
}

// ---------- status ----------
function setStatus(text, kind) {
  const el = $("status");
  el.textContent = text;
  el.classList.toggle("is-error", kind === "error");
  el.classList.toggle("is-busy", kind === "busy");
}
function setBusy(busy) {
  $("check-btn").disabled = busy;
  $("check-btn").textContent = busy ? "Checking…" : "Check link";
}

// ---------- Python (loaded on the first check) ----------
let pyPromise = null;
function loadPython() {
  if (!pyPromise) {
    pyPromise = (async () => {
      setStatus("Loading the ridgehop model, first check only (about 10 MB)…", "busy");
      const { loadPyodide } = await import(PYODIDE_URL);
      const py = await loadPyodide();
      await py.loadPackage(["numpy", "pyyaml", "micropip"]);
      const list = await fetch("py/wheels.txt");
      if (!list.ok) throw new Error("the ridgehop package for the browser is missing from this site build");
      const wheels = (await list.text()).split(/\s+/).filter((w) => w.endsWith(".whl"));
      const own = wheels.find((w) => w.startsWith("ridgehop-"));
      if (!own) throw new Error("the ridgehop package for the browser is missing from this site build");
      const micropip = py.pyimport("micropip");
      const url = (w) => new URL(`py/${w}`, location.href).href;
      for (const w of wheels.filter((x) => x !== own)) await micropip.install(url(w));
      // ridgehop's own dependencies (rasterio, mcp) are not needed: the page brings the terrain.
      await micropip.install.callKwargs(url(own), { deps: false });
      py.runPython(GLUE);
      return { plan: py.globals.get("_plan"), check: py.globals.get("_check") };
    })();
    pyPromise.catch(() => { pyPromise = null; });
  }
  return pyPromise;
}

function pyMessage(err) {
  const text = String(err && err.message ? err.message : err);
  const lines = text.trim().split("\n").filter(Boolean);
  const last = lines[lines.length - 1] || text;
  return last.replace(/^\w+(Error|Exception): /, "");
}

// ---------- terrain (AWS Terrain Tiles, in the browser) ----------
const tileCache = new Map();
function loadTile(key) {
  if (!tileCache.has(key)) {
    const [x, y] = key.split("/");
    const p = (async () => {
      const res = await fetch(TERRAIN_URL.replace("{z}", TERRAIN_ZOOM).replace("{x}", x).replace("{y}", y));
      if (!res.ok) throw new Error(`terrain tile ${TERRAIN_ZOOM}/${key}: HTTP ${res.status}`);
      const bmp = await createImageBitmap(await res.blob(), { colorSpaceConversion: "none", premultiplyAlpha: "none" });
      const canvas = document.createElement("canvas");
      canvas.width = 256;
      canvas.height = 256;
      const ctx = canvas.getContext("2d", { willReadFrequently: true });
      ctx.drawImage(bmp, 0, 0);
      return decodeTerrarium(ctx.getImageData(0, 0, 256, 256).data);
    })();
    p.catch(() => tileCache.delete(key));
    tileCache.set(key, p);
  }
  return tileCache.get(key);
}

async function terrain(lats, lons, onProgress) {
  const keys = tilesFor(lats, lons);
  const tiles = new Map();
  let done = 0;
  const queue = [...keys];
  const worker = async () => {
    while (queue.length) {
      const k = queue.shift();
      tiles.set(k, await loadTile(k));
      onProgress(++done, keys.length);
    }
  };
  await Promise.all(Array.from({ length: Math.min(6, keys.length) }, worker));
  return sampleElevation(lats, lons, tiles);
}

// ---------- check ----------
async function check() {
  if (!state.a || !state.b) {
    setStatus("Place A and B first: click the map or type their coordinates.", "error");
    return;
  }
  for (const p of [state.a, state.b]) {
    if (Math.abs(p[0]) > MAX_LAT) {
      setStatus(`The terrain source stops at ±${MAX_LAT}° latitude; use the CLI there.`, "error");
      return;
    }
  }
  const run = ++runId;
  const snapshot = { ...state };
  setBusy(true);
  $("result").hidden = true;
  try {
    const py = await loadPython();
    if (run !== runId) return;
    const plan = JSON.parse(py.plan(JSON.stringify({ a: snapshot.a, b: snapshot.b })));
    setStatus("Reading terrain…", "busy");
    const terr = await terrain(plan.lats, plan.lons, (n, total) => {
      if (run === runId) setStatus(`Reading terrain (${n} of ${total} tiles)…`, "busy");
    });
    if (run !== runId) return;
    setStatus("Running ITM…", "busy");
    const r = JSON.parse(
      py.check(
        JSON.stringify({
          a: snapshot.a, b: snapshot.b, preset: snapshot.preset, ha: snapshot.ha, hb: snapshot.hb,
          elevation_m: terr.elevation, step_m: plan.step_m, lats: plan.lats, lons: plan.lons,
        }),
      ),
    );
    if (run !== runId) return;
    const water = [];
    if (terr.raw[0] < -1) water.push("A");
    if (terr.raw[terr.raw.length - 1] < -1) water.push("B");
    if (water.length) {
      r.warnings.unshift(`point ${water.join(" and ")} looks like it is over water; the terrain there is taken as 0 m`);
    }
    showResult(r);
    remember(snapshot, r);
    setStatus("");
  } catch (err) {
    if (run !== runId) return;
    console.error(err);
    const msg = pyMessage(err);
    setStatus(/fetch|network|Failed to load|import/i.test(msg) && !/ITM|preset/i.test(msg)
      ? `Could not load what the check needs (${msg}). Check your connection and try again.`
      : `Could not check this link: ${msg}`, "error");
  } finally {
    if (run === runId) setBusy(false);
  }
}

function fmtKm(km) {
  return km < 10 ? `${km.toFixed(2)} km` : `${km.toFixed(1)} km`;
}

function showResult(r) {
  const v = $("verdict");
  v.className = `badge ${r.verdict}`;
  v.textContent = r.verdict;
  $("margin").textContent = `${r.margin_db >= 0 ? "+" : ""}${r.margin_db.toFixed(1)} dB`;
  const m = r.main_obstruction;
  const los = r.line_of_sight
    ? `clear; first Fresnel zone ${Math.round(m.fresnel_clearance_ratio * 100)}% clear at its tightest`
    : `blocked by ${Math.round(m.above_line_m)} m at ${fmtKm(m.distance_km)} from A`;
  const rad = r.radio;
  const facts = [
    ["Distance", fmtKm(r.distance_km)],
    ["Line of sight", los],
    ["ITM path loss", `${r.itm_loss_db.toFixed(1)} dB`],
    ["Ground", `A ${Math.round(r.elevation_a_m)} m · B ${Math.round(r.elevation_b_m)} m`],
    ["Radio", `${rad.preset} · ${rad.frequency_mhz} MHz · ${rad.tx_power_dbm} dBm · sensitivity ${rad.sensitivity_dbm.toFixed(1)} dBm`],
  ];
  $("facts").replaceChildren(...facts.flatMap(([k, val]) => [
    Object.assign(document.createElement("dt"), { textContent: k }),
    Object.assign(document.createElement("dd"), { textContent: val }),
  ]));
  $("warnings").replaceChildren(...r.warnings.map((w) => Object.assign(document.createElement("li"), { textContent: w })));
  $("cmd").textContent = r.command || cliCommand(state);
  drawProfile(r.profile, r.verdict);
  drawLine(r.verdict);
  if (obsMarker) map.removeLayer(obsMarker);
  obsMarker = null;
  if (r.obstruction_at) {
    obsMarker = L.marker(r.obstruction_at, { icon: L.divIcon({ className: "", html: '<div class="rh-marker obs">!</div>', iconSize: [18, 18], iconAnchor: [9, 9] }), title: "Main obstruction", keyboard: false, zIndexOffset: -1000 })
      .bindTooltip(`Main obstruction: ${Math.round(m.terrain_m)} m terrain, ${fmtKm(m.distance_km)} from A`)
      .addTo(map);
  }
  $("result").hidden = false;
}

function drawProfile(P, verdict) {
  const svg = $("profile");
  const W = 800, H = 150, pad = 12, n = P.d_km.length;
  const eff = P.terrain_m.map((v, i) => v + P.bulge_m[i]);
  const up = P.line_m.map((v, i) => v + P.fresnel_m[i]);
  const dn = P.line_m.map((v, i) => v - P.fresnel_m[i]);
  const f60 = P.line_m.map((v, i) => v - 0.6 * P.fresnel_m[i]);
  const ys = [...eff, ...up, ...dn];
  const yMin = Math.min(...ys) - 15, yMax = Math.max(...ys) + 15, xMax = P.distance_km || 1;
  const X = (x) => (pad + (x / xMax) * (W - 2 * pad)).toFixed(1);
  const Y = (y) => (H - pad - ((y - yMin) / (yMax - yMin || 1)) * (H - 2 * pad)).toFixed(1);
  const pts = (arr) => arr.map((y, i) => `${X(P.d_km[i])},${Y(y)}`).join(" ");
  const band = `${pts(up)} ${dn.map((_, i) => `${X(P.d_km[n - 1 - i])},${Y(dn[n - 1 - i])}`).join(" ")}`;
  const ground = `${X(0)},${H - pad} ${pts(eff)} ${X(xMax)},${H - pad}`;
  let obs = "";
  if (P.obstruction) {
    const oi = Math.min(n - 1, Math.round((P.obstruction.distance_km / xMax) * (n - 1)));
    obs = `<circle cx="${X(P.obstruction.distance_km)}" cy="${Y(P.obstruction.terrain_m + (P.bulge_m[oi] || 0))}" r="5" fill="#ff6b5e" stroke="#080808" stroke-width="1.5"/>`;
  }
  svg.innerHTML =
    `<polygon points="${band}" fill="#5ec8e0" fill-opacity=".14"/>` +
    `<polyline points="${pts(f60)}" fill="none" stroke="#5ec8e0" stroke-opacity=".7" stroke-width="1" stroke-dasharray="4 3" vector-effect="non-scaling-stroke"/>` +
    `<polygon points="${ground}" fill="#9a968c" fill-opacity=".35"/>` +
    `<polyline points="${pts(eff)}" fill="none" stroke="#e7e3d7" stroke-opacity=".8" stroke-width="1.5" vector-effect="non-scaling-stroke"/>` +
    `<polyline points="${pts(P.line_m)}" fill="none" stroke="${COLORS[verdict] || "#e7e3d7"}" stroke-width="2" vector-effect="non-scaling-stroke"/>` +
    obs;
  const ro = $("readout");
  ro.textContent = `${P.distance_km.toFixed(2)} km`;
  svg.onpointermove = (e) => {
    const box = svg.getBoundingClientRect();
    const i = Math.round(Math.max(0, Math.min(1, (e.clientX - box.left) / box.width)) * (n - 1));
    ro.textContent = `${P.d_km[i].toFixed(2)} km · ground ${P.terrain_m[i].toFixed(0)} m · LOS ${P.line_m[i].toFixed(0)} m`;
  };
  svg.onpointerleave = () => { ro.textContent = `${P.distance_km.toFixed(2)} km`; };
}

// ---------- recent links (kept in this browser) ----------
const knownPreset = (p) => !fullPresetList || presetList.includes(p);

function readRecent() {
  try {
    return parseRecent(localStorage.getItem(RECENT_KEY), knownPreset);
  } catch {
    return []; // storage can be blocked
  }
}

function writeRecent(list) {
  try {
    localStorage.setItem(RECENT_KEY, JSON.stringify(list));
  } catch {
    // The map works the same without it.
  }
  drawRecent(list);
}

function remember(s, r) {
  writeRecent(addRecent(readRecent(), {
    hash: formatHash(s), verdict: r.verdict, margin_db: r.margin_db, distance_km: r.distance_km,
  }));
}

function drawRecent(list) {
  $("recent").hidden = list.length === 0;
  $("recent-list").replaceChildren(...list.map((r) => {
    const h = parseHash(r.hash);
    const a = Object.assign(document.createElement("a"), {
      href: `#${r.hash}`,
      textContent: `${formatLatLon(h.a)} → ${formatLatLon(h.b)}`,
    });
    const margin = `${r.margin_db >= 0 ? "+" : ""}${r.margin_db.toFixed(1)} dB`;
    const note = Object.assign(document.createElement("span"), { textContent: ` ${r.verdict}, ${margin}, ${h.preset}` });
    const li = document.createElement("li");
    li.append(a, note);
    return li;
  }));
}
$("recent-clear").addEventListener("click", () => writeRecent([]));

// ---------- buttons ----------
$("example-btn").addEventListener("click", () => { location.hash = EXAMPLE; });
$("form").addEventListener("submit", (e) => {
  e.preventDefault();
  for (const k of Object.keys(fields)) if (fields[k] === document.activeElement) onField(k);
  check();
});

async function copy(text, btn, label) {
  try {
    await navigator.clipboard.writeText(text);
    btn.textContent = "Copied";
  } catch {
    window.prompt("Copy this:", text);
  }
  setTimeout(() => { btn.textContent = label; }, 1600);
}
$("copy-btn").addEventListener("click", () => {
  if (!state.a || !state.b) {
    setStatus("Place A and B first, then copy the link.", "error");
    return;
  }
  copy(location.href, $("copy-btn"), "Copy link");
});
$("cmd-btn").addEventListener("click", () => copy($("cmd").textContent, $("cmd-btn"), "Copy"));

// ---------- start ----------
await loadPresets();
fillPresets();
drawRecent(readRecent());
function fromHash() {
  const h = parseHash(location.hash, knownPreset);
  // Without a preset in the link, start with the one of the last link checked here.
  const last = parseHash(readRecent()[0]?.hash).preset;
  Object.assign(state, { a: h.a ?? null, b: h.b ?? null, preset: h.preset ?? last ?? DEFAULTS.preset, ha: h.ha ?? DEFAULTS.ha, hb: h.hb ?? DEFAULTS.hb });
  changed();
  fitPoints();
  if (state.a && state.b) check();
}
window.addEventListener("hashchange", fromHash);
fromHash();
