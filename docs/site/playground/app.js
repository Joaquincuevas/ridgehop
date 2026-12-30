// ridgehop web map: place A and B, sample terrain in the browser, run ridgehop's Python model with Pyodide.
// Pure helpers live in core.js; the Python side is src/ridgehop/webmap.py. Tracking issue: #226.
import {
  addRecent,
  COVER_RADII,
  DEFAULT_COVER_KM,
  DEFAULTS,
  MAX_AREA_TILES,
  MAX_LAT,
  PLACE_INTERVAL_MS,
  TERRAIN_MAX_ZOOM,
  TERRAIN_URL,
  TERRAIN_ZOOM,
  cliCommand,
  coverageLayout,
  decodeTerrarium,
  formatHash,
  formatLatLon,
  hillshade,
  paintCoverage,
  parseHash,
  parseLatLon,
  parsePlace,
  parsePlaces,
  parseRecent,
  placeUrl,
  sampleElevation,
  tileMetersPerPixel,
  tilesFor,
} from "./core.js";
import { createWasmItm } from "./wasm.js";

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
const WASM_BRIDGE = `
import sys
import types
import numpy as np
from pyodide.ffi import to_js

def _as_f64_js(elev_m):
    if isinstance(elev_m, (bytes, bytearray, memoryview)):
        arr = np.frombuffer(elev_m, dtype=np.float64)
    else:
        arr = np.asarray(elev_m, dtype=np.float64)
    return arr, to_js(arr)

def _wasm_path_loss(elev_m, step_m, h_tx_m, h_rx_m, f_mhz, *, time=0.9, situation=0.5, n0=301.0, eps=15.0, sgm=0.005, climate=5, vertical=True):
    arr, js_arr = _as_f64_js(elev_m)
    if len(arr) < 3:
        raise ValueError("the profile needs at least 3 points")
    if not 20 <= f_mhz <= 20000:
        raise ValueError("ITM is valid between 20 MHz and 20 GHz")
    res = _wasm_itm.pathLoss(
        js_arr, float(step_m), float(h_tx_m), float(h_rx_m), float(f_mhz),
        float(time), float(situation), float(n0), float(eps), float(sgm), int(climate), bool(vertical),
    )
    return {
        "loss_db": float(res.loss_db),
        "free_space_db": float(res.free_space_db),
        "mode": str(res.mode),
        "warning": int(res.warning),
    }

def _wasm_path_loss_radial(elev_m, step_m, h_tx_m, h_rx_m, f_mhz, *, time=0.9, situation=0.5, n0=301.0, eps=15.0, sgm=0.005, climate=5, vertical=True):
    arr, js_arr = _as_f64_js(elev_m)
    if len(arr) < 3:
        raise ValueError("the profile needs at least 3 points")
    if not 20 <= f_mhz <= 20000:
        raise ValueError("ITM is valid between 20 MHz and 20 GHz")
    out = _wasm_itm.pathLossRadial(
        js_arr, float(step_m), float(h_tx_m), float(h_rx_m), float(f_mhz),
        float(time), float(situation), float(n0), float(eps), float(sgm), int(climate), bool(vertical),
    )
    return list(out.to_py())

_m = types.ModuleType("ridgehop_native")
_m.path_loss = _wasm_path_loss
_m.path_loss_radial = _wasm_path_loss_radial
sys.modules["ridgehop_native"] = _m
`;
const GLUE = `
import json
import numpy as np
from pyodide.ffi import to_js
from ridgehop import itm, webmap

def _native_available():
    return bool(itm.native_available())

def _plan(s):
    q = json.loads(s)
    return json.dumps(webmap.plan(q["a"], q["b"]))

def _check(s):
    q = json.loads(s)
    r = webmap.check(q["a"], q["b"], q["elevation_m"], q["step_m"], q["preset"], q["ha"], q["hb"], q["lats"], q["lons"])
    return json.dumps(r, default=float)

# The search or sweep that is running; the page calls _step until it is done, then _result.
_work = None

def _from_page(sample):
    def elevation(lats, lons):
        out = sample(to_js(lats), to_js(lons))
        if out is None:
            raise webmap.TerrainMissing
        return np.asarray(out.to_py())
    return elevation

def _spot_start(s, sample):
    global _work
    q = json.loads(s)
    _work = webmap.SpotSearch(
        q["a"], q["b"], q["preset"], _from_page(sample), height_a_m=q["ha"], height_b_m=q["hb"], spot_height_m=q["spot"]
    )

def _cover_start(s, sample):
    global _work
    q = json.loads(s)
    _work = webmap.CoverageSweep(q["a"], q["cover"], q["preset"], _from_page(sample), height_a_m=q["ha"], height_b_m=q["hb"])
    return json.dumps(_work.grid())

def _cover_bands():
    return to_js(_work.bands())

def _step():
    return json.dumps(_work.step())

def _result():
    return json.dumps(_work.result())
`;
// The example in the form's placeholders: a hill in Santiago, Chile, and the foothills 10 km away.
const EXAMPLE = "a=-33.42530,-70.63310&b=-33.39610,-70.53690&preset=meshtastic/US/LONG_FAST&ha=2&hb=2";
const RECENT_KEY = "ridgehop.recent"; // only in this browser; nothing is sent anywhere
const COLORS = { reachable: "#5ee0a0", marginal: "#f5b84a", unreachable: "#ff6b5e" };
const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
const $ = (id) => document.getElementById(id);

const state = { a: null, b: null, preset: DEFAULTS.preset, ha: DEFAULTS.ha, hb: DEFAULTS.hb, spot: null, cover: null };
// spot: height of the third radio while "Find a spot" is open. cover: radius in km while the map shows how far A reaches.
let presetList = FALLBACK_PRESETS;
let fullPresetList = false;
let runId = 0;

// ---------- map ----------
const map = L.map("map", { worldCopyJump: true, zoomControl: true }).setView([20, 0], 2);
const OSM_ATTRIBUTION = '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors';
const osmLayer = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  maxZoom: 19,
  className: "wm-osm",
  attribution: OSM_ATTRIBUTION,
}).addTo(map);
// OpenTopoMap has no tiles above zoom 17; Leaflet enlarges those, so the view stays the same when switching.
const topoLayer = L.tileLayer("https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png", {
  maxNativeZoom: 17,
  maxZoom: 19,
  className: "wm-topo",
  attribution: `Map data: ${OSM_ATTRIBUTION}, SRTM. Map style: © <a href="https://opentopomap.org">OpenTopoMap</a> (<a href="https://creativecommons.org/licenses/by-sa/3.0/">CC-BY-SA</a>)`,
});
// Hillshade sits in its own pane above the darkened basemap (so the basemap's filter does not invert
// the lighting) and below overlays (coverage, lines) and markers.
const hillshadePane = map.createPane("hillshade");
hillshadePane.style.zIndex = "250";
hillshadePane.style.pointerEvents = "none";

const TERRAIN_ATTRIBUTION = 'Terrain: <a href="https://github.com/tilezen/joerd/blob/master/docs/attribution.md">Terrain Tiles</a> (Mapzen and others)';
const HILLSHADE_CACHE_MAX = 256;
const hillshadeCache = new Map(); // "z/x/y" -> Promise<ImageData>, so each tile is shaded once

function loadHillshade(z, x, y) {
  const key = `${z}/${x}/${y}`;
  if (!hillshadeCache.has(key)) {
    const elev = (z === TERRAIN_ZOOM && tileCache.get(`${x}/${y}`)) || fetchTile(z, x, y);
    const p = elev.then((e) => new ImageData(hillshade(e, 256, 256, tileMetersPerPixel(z, y)), 256, 256));
    p.catch(() => hillshadeCache.delete(key));
    if (hillshadeCache.size >= HILLSHADE_CACHE_MAX) hillshadeCache.delete(hillshadeCache.keys().next().value);
    hillshadeCache.set(key, p);
  }
  return hillshadeCache.get(key);
}

const HillshadeLayer = L.GridLayer.extend({
  createTile(coords, done) {
    const tile = document.createElement("canvas");
    const size = this.getTileSize();
    tile.width = size.x;
    tile.height = size.y;
    const n = 2 ** coords.z;
    if (coords.y < 0 || coords.y >= n) {
      setTimeout(() => done(null, tile), 0);
      return tile;
    }
    const x = ((coords.x % n) + n) % n;
    loadHillshade(coords.z, x, coords.y).then(
      (img) => {
        tile.getContext("2d").putImageData(img, 0, 0);
        done(null, tile);
      },
      () => done(null, tile), // a failed tile stays transparent and shows no error
    );
    return tile;
  },
});

const hillshadeLayer = new HillshadeLayer({
  pane: "hillshade",
  maxNativeZoom: TERRAIN_MAX_ZOOM,
  maxZoom: 19,
  opacity: 0.32,
  attribution: TERRAIN_ATTRIBUTION,
});

const ReliefControl = L.Control.extend({
  options: { position: "topright" },
  onAdd() {
    const div = L.DomUtil.create("div", "leaflet-bar wm-relief-ctl");
    const btn = L.DomUtil.create("button", "wm-relief", div);
    btn.id = "relief-btn";
    btn.type = "button";
    btn.textContent = "Relief";
    btn.setAttribute("aria-pressed", "false");
    L.DomEvent.disableClickPropagation(div);
    L.DomEvent.disableScrollPropagation(div);
    btn.addEventListener("click", () => {
      const on = !map.hasLayer(hillshadeLayer);
      if (on) hillshadeLayer.addTo(map);
      else map.removeLayer(hillshadeLayer);
      btn.setAttribute("aria-pressed", String(on));
    });
    return div;
  },
});
new ReliefControl().addTo(map);
const layersControl = L.control.layers({ OpenStreetMap: osmLayer, OpenTopoMap: topoLayer }).addTo(map);
// Close the list after a choice. On a phone only a tap on the map would close it, and that tap also places a point.
layersControl.getContainer().addEventListener("click", (e) => {
  if (e.defaultPrevented || !e.target.matches("input")) return;
  layersControl.collapse();
  layersControl.getContainer().querySelector("a").focus();
});
const icon = (cls, text) => L.divIcon({ className: "", html: `<div class="rh-marker ${cls}">${text}</div>`, iconSize: [28, 28], iconAnchor: [14, 14] });
const markers = { a: null, b: null };
let line = null;
let obsMarker = null;
let spotLayer = null; // numbered spots and the hops of the selected one
let coverLayer = null; // how far A reaches: the coloured image and its circle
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
      .on("dragstart", () => { if (which === "a" || state.cover === null) clearResult(); })
      .on("drag", (e) => { state[which] = [e.latlng.lat, e.latlng.lng]; drawLine(); syncFields(); })
      .on("dragend", () => { ignoreClicksUntil = performance.now() + 400; if (which === "b") changedB(); else changed(); })
      .addTo(map);
  } else {
    markers[which].setLatLng(p);
  }
}

// `faint`: the direct link while the map shows the hops of a spot.
function drawLine(verdict, faint = false) {
  if (line) map.removeLayer(line);
  line = null;
  if (!state.a || !state.b) return;
  line = L.polyline([state.a, state.b], {
    color: verdict ? COLORS[verdict] : "#e7e3d7",
    weight: verdict && !faint ? 4 : 2,
    opacity: faint ? 0.6 : 0.9,
    dashArray: verdict && !faint ? null : "6 6",
    interactive: false,
  }).addTo(map);
}

// The panel floats over the map on wide screens: how much of the map's left side it covers.
const panelOverlaps = () => window.matchMedia("(min-width: 701px)").matches;
const leftPadding = () => (panelOverlaps() ? document.querySelector(".wm-panel").offsetWidth + 36 : 24);

// Fit both points in the part of the map the panel does not cover.
function fitPoints(extra = []) {
  const pts = [state.a, state.b, ...extra].filter(Boolean);
  if (!pts.length) return;
  const overlay = panelOverlaps();
  const left = leftPadding();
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
  // Over a coverage map a click asks about that place, so it moves B and keeps the colours.
  const which = !state.a ? "a" : !state.b || state.cover !== null ? "b" : nearest(e.latlng);
  state[which] = p;
  if (which === "b") changedB();
  else changed();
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
  hideResults();
  setBusy(null);
  setStatus("");
}

function hideResults() {
  $("result").hidden = true;
  $("spots").hidden = true;
  $("cover").hidden = true;
  if (obsMarker) map.removeLayer(obsMarker);
  obsMarker = null;
  if (spotLayer) map.removeLayer(spotLayer);
  spotLayer = null;
  if (coverLayer) map.removeLayer(coverLayer);
  coverLayer = null;
}

// Any change to A, B, heights or preset: redraw, keep the link current, drop the old result.
function changed({ spot = null, cover = null } = {}) {
  state.spot = spot;
  state.cover = cover;
  placeMarker("a");
  placeMarker("b");
  drawLine();
  syncFields();
  writeHash();
  clearResult();
  clearPlaces();
}

// How far A reaches does not depend on where B is: moving B keeps that result.
function changedB() {
  if (state.cover === null) { changed(); return; }
  placeMarker("b");
  drawLine();
  syncFields();
  writeHash();
  clearPlaces();
}

function onField(k) {
  const el = fields[k];
  if (k === "a" || k === "b") {
    const done = k === "b" ? changedB : changed;
    if (el.value.trim() === "") { state[k] = null; done(); return; }
    const p = parseLatLon(el.value);
    if (!p) { el.setAttribute("aria-invalid", "true"); return; }
    state[k] = p;
    done();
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
// "check", "spot", "cover" or null: which button is working. The others wait for it.
function setBusy(what) {
  $("check-btn").disabled = what !== null;
  $("spot-btn").disabled = what !== null;
  $("cover-btn").disabled = what !== null;
  $("check-btn").textContent = what === "check" ? "Checking…" : "Check link";
  $("spot-btn").textContent = what === "spot" ? "Searching…" : "Find a spot";
  $("cover-btn").textContent = what === "cover" ? "Working out how far A reaches…" : "See how far A reaches";
}

// ---------- Python (loaded on the first check) ----------
const WASM_TIMEOUT_MS = 10_000;

async function loadWasm() {
  if (typeof WebAssembly !== "object") return null;
  const ctrl = typeof AbortController === "function" ? new AbortController() : null;
  let timer;
  const timedOut = new Promise((resolve) => {
    timer = setTimeout(() => {
      ctrl?.abort();
      resolve(null);
    }, WASM_TIMEOUT_MS);
  });
  const work = (async () => {
    try {
      const res = await fetch("wasm/ridgehop_itm.wasm", ctrl ? { signal: ctrl.signal } : {});
      if (!res.ok) return null;
      let instance;
      try {
        ({ instance } = await WebAssembly.instantiateStreaming(res.clone()));
      } catch {
        ({ instance } = await WebAssembly.instantiate(await res.arrayBuffer()));
      }
      return createWasmItm(instance);
    } catch {
      return null;
    }
  })();
  try {
    return await Promise.race([work, timedOut]);
  } finally {
    clearTimeout(timer);
  }
}

let pyPromise = null;
function loadPython() {
  if (!pyPromise) {
    pyPromise = (async () => {
      setStatus("Loading the ridgehop model, first time only (about 10 MB)…", "busy");
      const wasmPromise = loadWasm();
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
      const wasmItm = await wasmPromise;
      if (wasmItm) {
        py.globals.set("_wasm_itm", wasmItm);
        py.runPython(WASM_BRIDGE);
      }
      py.runPython(GLUE);
      document.documentElement.dataset.itmModel = py.globals.get("_native_available")() ? "rust-wasm" : "python";
      const [plan, check, spotStart, coverStart, coverBands, step, result] =
        ["_plan", "_check", "_spot_start", "_cover_start", "_cover_bands", "_step", "_result"].map((f) => py.globals.get(f));
      return { plan, check, spotStart, coverStart, coverBands, step, result };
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
async function fetchTile(z, x, y) {
  const res = await fetch(TERRAIN_URL.replace("{z}", z).replace("{x}", x).replace("{y}", y));
  if (!res.ok) throw new Error(`terrain tile ${z}/${x}/${y}: HTTP ${res.status}`);
  const bmp = await createImageBitmap(await res.blob(), { colorSpaceConversion: "none", premultiplyAlpha: "none" });
  const canvas = document.createElement("canvas");
  canvas.width = 256;
  canvas.height = 256;
  const ctx = canvas.getContext("2d", { willReadFrequently: true });
  ctx.drawImage(bmp, 0, 0);
  bmp.close?.();
  return decodeTerrarium(ctx.getImageData(0, 0, 256, 256).data);
}

const tileCache = new Map();
function loadTile(key) {
  if (!tileCache.has(key)) {
    const [x, y] = key.split("/");
    const p = fetchTile(TERRAIN_ZOOM, x, y);
    p.catch(() => tileCache.delete(key));
    tileCache.set(key, p);
  }
  return tileCache.get(key);
}

// Load the tiles that `into` does not hold yet, six at a time.
async function loadTiles(wanted, into, onProgress) {
  const keys = wanted.filter((k) => !into.has(k));
  let done = 0;
  const queue = [...keys];
  const worker = async () => {
    while (queue.length) {
      const k = queue.shift();
      into.set(k, await loadTile(k));
      onProgress(++done, keys.length);
    }
  };
  await Promise.all(Array.from({ length: Math.min(6, keys.length) }, worker));
}

async function terrain(lats, lons, onProgress) {
  const tiles = new Map();
  await loadTiles(tilesFor(lats, lons), tiles, onProgress);
  return sampleElevation(lats, lons, tiles);
}

/**
 * Run what `start(sample)` started in Python (a search or a sweep) step by step, loading the terrain it asks for.
 * `progress(p)` runs about ten times a second. Resolves to the terrain read, or null when `current()` turns false.
 */
async function runSteps(py, start, { tooFar, progress, current }) {
  const tiles = new Map();
  let missing = [];
  start((lats, lons) => {
    const keys = tilesFor(lats, lons);
    missing = keys.filter((k) => !tiles.has(k));
    return missing.length ? undefined : Float64Array.from(sampleElevation(lats, lons, tiles).elevation);
  });
  let p;
  let drawn = performance.now();
  do {
    p = JSON.parse(py.step());
    if (p.needs_terrain) {
      if (tiles.size + missing.length > MAX_AREA_TILES) throw new Error(tooFar);
      await loadTiles(missing, tiles, (n, total) => {
        if (current()) setStatus(`Reading terrain (${n} of ${total} tiles)…`, "busy");
      });
    } else if (p.done < p.total && performance.now() - drawn > 100) { // let the page draw and react
      progress(p);
      await pause();
      drawn = performance.now();
    }
    if (!current()) return null;
  } while (p.needs_terrain || p.done < p.total);
  return tiles;
}

// ---------- check ----------
function pointsReady(needsB = true) {
  if (!state.a || (needsB && !state.b)) {
    setStatus(`Place ${needsB ? "A and B" : "A"} first: click the map or type ${needsB ? "their" : "its"} coordinates.`, "error");
    return false;
  }
  if ([state.a, needsB ? state.b : state.a].some((p) => Math.abs(p[0]) > MAX_LAT)) {
    setStatus(`The terrain source stops at ±${MAX_LAT}° latitude; use the CLI there.`, "error");
    return false;
  }
  return true;
}

function showError(err, what) {
  console.error(err);
  const msg = pyMessage(err);
  setStatus(/fetch|network|Failed to load|import/i.test(msg) && !/ITM|preset/i.test(msg)
    ? `Could not load what this needs (${msg}). Check your connection and try again.`
    : `${what}: ${msg}`, "error");
}

async function check() {
  if (!pointsReady()) return;
  const run = ++runId;
  state.spot = null;
  state.cover = null;
  writeHash();
  const snapshot = { ...state };
  setBusy("check");
  hideResults();
  drawLine();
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
    if (run === runId) showError(err, "Could not check this link");
  } finally {
    if (run === runId) setBusy(null);
  }
}

function fmtDb(db) {
  return `${db >= 0 ? "+" : ""}${db.toFixed(1)} dB`;
}

function fmtKm(km) {
  return km < 10 ? `${km.toFixed(2)} km` : `${km.toFixed(1)} km`;
}

function showResult(r) {
  const v = $("verdict");
  v.className = `badge ${r.verdict}`;
  v.textContent = r.verdict;
  $("margin").textContent = fmtDb(r.margin_db);
  $("spot-offer").hidden = r.verdict === "reachable";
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

// ---------- find a spot: where a third radio connects A and B ----------
const pause = () => new Promise((resolve) => setTimeout(resolve));

async function findSpot(height) {
  if (!pointsReady()) return;
  const run = ++runId;
  state.spot = height;
  state.cover = null;
  $("hs-in").value = height;
  writeHash(); // the link opens this search again
  const snapshot = { ...state };
  setBusy("spot");
  hideResults();
  drawLine();
  try {
    const py = await loadPython();
    if (run !== runId) return;
    setStatus("Looking for high points…", "busy");
    const tiles = await runSteps(py, (sample) => py.spotStart(JSON.stringify(snapshot), sample), {
      tooFar: "A and B are too far apart to search in the browser. `ridgehop repeater` in the CLI has no such limit.",
      progress: (p) => setStatus(`Checking spot ${p.done} of ${p.total}…`, "busy"),
      current: () => run === runId,
    });
    if (!tiles) return;
    const r = JSON.parse(py.result());
    for (const x of r.spots) x.water = sampleElevation([x.at[0]], [x.at[1]], tiles).raw[0] < -1;
    showSpots(r, snapshot);
    setStatus("");
  } catch (err) {
    if (run === runId) showError(err, "Could not search for a spot");
  } finally {
    if (run === runId) setBusy(null);
  }
}

function showSpots(r, s) {
  const spots = r.spots.filter((x) => x.verdict !== "unreachable");
  const where = `within ${+r.radius_km.toFixed(1)} km of the line`;
  const direct = r.direct.verdict === "reachable"
    ? `A and B already reach each other (${fmtDb(r.direct.margin_db)}), so a third radio is optional. `
    : `On their own, A and B are ${r.direct.verdict} (${fmtDb(r.direct.margin_db)}). `;
  let text;
  if (spots.length) {
    text = `Best of ${r.evaluated} high points ${where}, with its antenna at ${s.spot} m. Each one shows the margin of its weaker hop; the spots that also work a few steps away come first.`;
  } else {
    text = `None of the ${r.evaluated} high points checked ${where} connects both, with the antenna at ${s.spot} m. The closest misses by ${(-r.spots[0].margin_db).toFixed(1)} dB. Try a taller antenna, or plan several radios with the CLI (--max-repeaters 2).`;
  }
  $("spots-summary").textContent = direct + text;
  $("spot-cmd").textContent = r.command;
  drawLine(r.direct.verdict, true);

  spotLayer = L.layerGroup().addTo(map);
  const hops = L.layerGroup().addTo(spotLayer);
  const pins = spots.map((x, i) => L.marker(x.at, { icon: spotIcon(i, false), title: `Spot ${i + 1}: ${x.verdict}, ${fmtDb(x.margin_db)}` })
    .on("click", () => select(i))
    .addTo(spotLayer));
  const rows = spots.map((x, i) => spotRow(x, i, s, () => select(i)));
  $("spots-list").replaceChildren(...rows);

  function select(i) {
    hops.clearLayers();
    for (const [from, to, hop] of [[s.a, spots[i].at, spots[i].a], [spots[i].at, s.b, spots[i].b]]) {
      L.polyline([from, to], { color: COLORS[hop.verdict], weight: 4, opacity: 0.9, interactive: false }).addTo(hops);
    }
    pins.forEach((pin, j) => pin.setIcon(spotIcon(j, j === i)).setZIndexOffset(j === i ? 1000 : 0));
    rows.forEach((row, j) => {
      row.classList.toggle("is-on", j === i);
      row.querySelector("button").setAttribute("aria-pressed", String(j === i));
    });
  }
  if (spots.length) select(0);
  $("spots").hidden = false;
  fitPoints(spots.map((x) => x.at));
  $("spots").scrollIntoView({ block: "start", behavior: reduceMotion ? "auto" : "smooth" });
}

function spotIcon(i, on) {
  return L.divIcon({ className: "", html: `<div class="rh-marker spot${on ? " is-on" : ""}">${i + 1}</div>`, iconSize: [24, 24], iconAnchor: [12, 12] });
}

function spotRow(x, i, s, onSelect) {
  const el = (tag, props, ...children) => {
    const node = Object.assign(document.createElement(tag), props);
    node.append(...children);
    return node;
  };
  const btn = el("button", { type: "button", className: "wm-spot" },
    el("span", { className: "dot dot-spot", textContent: i + 1 }),
    el("strong", { textContent: fmtDb(x.margin_db) }),
    el("span", { className: `badge ${x.verdict}`, textContent: x.verdict }));
  btn.addEventListener("click", onSelect);
  // Each hop is a normal link of this page: it opens that check, with its terrain profile, and Back returns here.
  const hop = (from, to, ha, hb, label, h) => el("a", {
    href: `#${formatHash({ a: from, b: to, preset: s.preset, ha, hb })}`,
    title: "Check this hop",
    textContent: `${label} ${fmtDb(h.margin_db)}, ${fmtKm(h.distance_km)}`,
  });
  return el("li", {}, btn,
    el("p", {}, hop(s.a, x.at, s.ha, s.spot, `A to ${i + 1}:`, x.a), " · ", hop(x.at, s.b, s.spot, s.hb, `${i + 1} to B:`, x.b)),
    el("p", { textContent: `Also connects 40 m away: ${x.nearby_ok} of 4 directions` }),
    el("p", { className: "mono", textContent: `${formatLatLon(x.at)} · ${x.water ? "looks like water" : `ground ${Math.round(x.elevation_m)} m`}` }));
}

// ---------- how far A reaches ----------
const COVER_PX = 512; // side of the coverage image
const FIRST_DIRECTIONS = 15; // one every 24 degrees: with fewer, the first colours say little about the place
const rgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
const COVER_COLORS = [undefined, undefined, [...rgb(COLORS.marginal), 150], [...rgb(COLORS.reachable), 130]]; // by band
let lastCover = null; // the last finished one, to show it again without computing it: { key, bands, grid, result }

function drawCoverage(s, grid) {
  const { bounds, index } = coverageLayout(s.a, s.cover * 1000, grid, COVER_PX);
  const canvas = Object.assign(document.createElement("canvas"), { width: COVER_PX, height: COVER_PX });
  const ctx = canvas.getContext("2d");
  const img = ctx.createImageData(COVER_PX, COVER_PX);
  if (coverLayer) map.removeLayer(coverLayer);
  coverLayer = L.layerGroup([
    L.circle(s.a, { radius: s.cover * 1000, color: "#e7e3d7", weight: 1.5, opacity: 0.8, dashArray: "4 6", fill: false, interactive: false }),
  ]).addTo(map);
  const layer = L.imageOverlay(canvas.toDataURL(), bounds, { interactive: false, alt: "Where another radio would connect with A" }).addTo(coverLayer);
  map.fitBounds(bounds, { paddingTopLeft: [leftPadding(), 16], paddingBottomRight: [16, 16], animate: !reduceMotion });
  return (bands) => {
    paintCoverage(bands, index, grid, COVER_COLORS, img.data);
    ctx.putImageData(img, 0, 0);
    layer.setUrl(canvas.toDataURL());
  };
}

async function showCoverage(radius) {
  if (!pointsReady(false)) return;
  const run = ++runId;
  state.cover = radius;
  state.spot = null;
  $("cover-in").value = radius;
  writeHash(); // the link opens this map again
  const snapshot = { ...state };
  const key = JSON.stringify([snapshot.a, radius, snapshot.preset, snapshot.ha, snapshot.hb]);
  setBusy("cover");
  hideResults();
  drawLine();
  try {
    if (lastCover?.key !== key) {
      const py = await loadPython();
      if (run !== runId) return;
      setStatus("Reading terrain…", "busy");
      let grid;
      let paint = null;
      let painted = 0; // directions on the map, and when they were drawn
      let paintedAt = 0;
      const tiles = await runSteps(py, (sample) => { grid = JSON.parse(py.coverStart(JSON.stringify(snapshot), sample)); }, {
        tooFar: `A circle of ${radius} km needs too much terrain for a browser this far from the equator. Choose a smaller one, or use \`ridgehop coverage\` in the CLI.`,
        progress: (p) => {
          setStatus(`${Math.floor((100 * p.done) / p.total)}% done. The colours are rough until it finishes.`, "busy");
          paint ??= drawCoverage(snapshot, grid);
          if (p.directions < FIRST_DIRECTIONS || p.directions === painted || performance.now() - paintedAt < 400) return; // encoding the image takes time too
          painted = p.directions;
          paintedAt = performance.now();
          paint(py.coverBands());
        },
        current: () => run === runId,
      });
      if (!tiles) return;
      const result = JSON.parse(py.result());
      result.water = sampleElevation([snapshot.a[0]], [snapshot.a[1]], tiles).raw[0] < -1;
      lastCover = { key, grid, result, bands: py.coverBands().slice() };
    }
    drawCoverage(snapshot, lastCover.grid)(lastCover.bands);
    showCoverageResult(lastCover.result, snapshot);
    setStatus("");
  } catch (err) {
    if (run === runId) showError(err, "Could not work out how far A reaches");
  } finally {
    if (run === runId) setBusy(null);
  }
}

function showCoverageResult(r, s) {
  const pct = (x) => (x > 0 && x < 0.01 ? "under 1%" : `${Math.round(100 * x)}%`);
  const { reachable: ok, marginal: maybe } = r;
  const far = Math.max(ok.max_distance_km, maybe.max_distance_km);
  const who = `another radio with its antenna at ${+s.hb} m (B's height)`;
  const share = ok.share + maybe.share
    ? `Within ${r.radius_km} km, A at ${+s.ha} m reaches ${who} in ${pct(ok.share)} of the circle, and ${pct(maybe.share)} more is marginal. The farthest point is ${fmtKm(far)} away${far > 0.98 * r.radius_km ? `, at the edge: ${r.radius_km < COVER_RADII.at(-1) ? "a wider circle" : "the command below, with a larger --radius,"} may show more` : ""}.`
    : `Within ${r.radius_km} km, A at ${+s.ha} m reaches no point where ${who} would connect. Try a taller antenna or a higher place.`;
  $("cover-summary").textContent = `${share} Click the map to put B there, then press Check link for the margin of that link.`;
  $("cover-warnings").replaceChildren(...(r.water
    ? [Object.assign(document.createElement("li"), { textContent: "point A looks like it is over water; the terrain there is taken as 0 m" })]
    : []));
  $("cover-cmd").textContent = r.command;
  $("cover").hidden = false;
  $("cover").scrollIntoView({ block: "start", behavior: reduceMotion ? "auto" : "smooth" });
}

// ---------- go to a place ----------
const PLACE_ZOOM = 14; // close enough to click a hilltop
const PLACE_TIMEOUT_MS = 12_000;
const placeCache = new Map(); // answers by query, for as long as the page is open
let placePin = null;
let placeRun = 0;
let lastPlaceRequest = -Infinity;

function setPlaceStatus(text, kind) {
  const el = $("place-status");
  el.textContent = text;
  el.classList.toggle("is-error", kind === "error");
  el.classList.toggle("is-busy", kind === "busy");
}

// Drop the results. A search still on its way is dropped too, so it cannot move the map later.
function clearPlaces() {
  placeRun++;
  $("place-btn").disabled = false;
  $("place-list").replaceChildren();
  setPlaceStatus("");
  if (placePin) map.removeLayer(placePin);
  placePin = null;
}

// Move the map; A and B stay where they are.
function goToPlace(at, bounds, name) {
  map.fitBounds(bounds ?? [at, at], {
    maxZoom: PLACE_ZOOM,
    paddingTopLeft: [leftPadding(), 36],
    paddingBottomRight: [36, 36],
    animate: false, // places are far apart, and Leaflet drops a move that starts while another is still animating
  });
  if (placePin) map.removeLayer(placePin);
  placePin = L.marker(at, { icon: L.divIcon({ className: "", html: '<div class="rh-place"></div>', iconSize: [14, 14], iconAnchor: [7, 7] }), interactive: false, keyboard: false, zIndexOffset: -1000 }).addTo(map);
  setPlaceStatus(`Map moved to ${name}.`);
}

function showPlaces(places) {
  const buttons = places.map((p, i) => {
    const btn = Object.assign(document.createElement("button"), { type: "button", textContent: p.name });
    btn.append(Object.assign(document.createElement("span"), { textContent: p.detail }));
    btn.addEventListener("click", () => select(i));
    return btn;
  });
  function select(i) {
    buttons.forEach((b, j) => b.setAttribute("aria-pressed", String(j === i)));
    goToPlace(places[i].at, places[i].bounds, places[i].name);
  }
  $("place-list").replaceChildren(...buttons.map((b) => {
    const li = document.createElement("li");
    li.append(b);
    return li;
  }));
  select(0);
}

// `current()` is false once the visitor has moved on: a search still waiting for its turn is then never sent.
async function fetchPlaces(query, current) {
  const key = query.toLowerCase();
  if (placeCache.has(key)) return placeCache.get(key);
  const wait = lastPlaceRequest + PLACE_INTERVAL_MS - performance.now();
  if (wait > 0) await new Promise((resolve) => setTimeout(resolve, wait));
  if (!current()) return [];
  lastPlaceRequest = performance.now();
  const res = await fetch(placeUrl(query), { signal: AbortSignal.timeout(PLACE_TIMEOUT_MS) });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const places = parsePlaces(await res.json());
  placeCache.set(key, places);
  return places;
}

async function searchPlace() {
  clearPlaces();
  const asked = parsePlace($("place-in").value);
  if (!asked) return;
  if (asked.point) {
    goToPlace(asked.point, null, formatLatLon(asked.point));
    return;
  }
  if (asked.coordinates) {
    setPlaceStatus("That looks like coordinates, so it was not sent. Type them as lat, lon in decimal degrees: -33.42530, -70.63310", "error");
    return;
  }
  const run = placeRun;
  $("place-btn").disabled = true;
  setPlaceStatus("Searching OpenStreetMap…", "busy");
  try {
    const places = await fetchPlaces(asked.query, () => run === placeRun);
    if (run !== placeRun) return;
    if (places.length) showPlaces(places);
    else setPlaceStatus(`OpenStreetMap found no place called “${asked.query}”. Check the spelling, or add the region or country.`, "error");
  } catch (err) {
    console.error(err);
    if (run === placeRun) setPlaceStatus("OpenStreetMap's search did not answer. Try again in a minute, move the map by hand, or type lat, lon.", "error");
  } finally {
    if (run === placeRun) $("place-btn").disabled = false;
  }
}
$("place-form").addEventListener("submit", (e) => {
  e.preventDefault();
  searchPlace();
});
$("place-in").addEventListener("input", () => { if ($("place-in").value.trim() === "") clearPlaces(); });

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
    const note = Object.assign(document.createElement("span"), { textContent: ` ${r.verdict}, ${fmtDb(r.margin_db)}, ${h.preset}` });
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

$("spot-btn").addEventListener("click", () => findSpot(Number($("hs-in").value || DEFAULTS.spot)));
$("spot-offer-btn").addEventListener("click", () => $("spot-btn").click());
$("spot-form").addEventListener("submit", (e) => {
  e.preventDefault();
  findSpot(Number($("hs-in").value || DEFAULTS.spot));
});

$("cover-in").append(...COVER_RADII.map((km) => new Option(`${km} km`, km, false, km === DEFAULT_COVER_KM)));
$("cover-btn").addEventListener("click", () => showCoverage(Number($("cover-in").value)));
$("cover-in").addEventListener("change", () => showCoverage(Number($("cover-in").value)));
$("cover-form").addEventListener("submit", (e) => e.preventDefault());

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
  if (!state.a || (!state.b && state.cover === null)) {
    setStatus("Place A and B first, then copy the link.", "error");
    return;
  }
  copy(location.href, $("copy-btn"), "Copy link");
});
$("cmd-btn").addEventListener("click", () => copy($("cmd").textContent, $("cmd-btn"), "Copy"));
$("spot-cmd-btn").addEventListener("click", () => copy($("spot-cmd").textContent, $("spot-cmd-btn"), "Copy"));
$("cover-cmd-btn").addEventListener("click", () => copy($("cover-cmd").textContent, $("cover-cmd-btn"), "Copy"));

// ---------- start ----------
await loadPresets();
fillPresets();
drawRecent(readRecent());
function fromHash() {
  const h = parseHash(location.hash, knownPreset);
  // Without a preset in the link, start with the one of the last link checked here.
  const last = parseHash(readRecent()[0]?.hash).preset;
  Object.assign(state, { a: h.a ?? null, b: h.b ?? null, preset: h.preset ?? last ?? DEFAULTS.preset, ha: h.ha ?? DEFAULTS.ha, hb: h.hb ?? DEFAULTS.hb });
  changed(h);
  fitPoints();
  if (state.a && h.cover !== undefined) { showCoverage(h.cover); return; }
  if (!state.a || !state.b) return;
  if (h.spot === undefined) check();
  else findSpot(h.spot);
}
window.addEventListener("hashchange", fromHash);
fromHash();
